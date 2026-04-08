import logging
import os
from contextlib import asynccontextmanager
from pathlib import Path

from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.staticfiles import StaticFiles

from helix.config import settings
from helix.core.graph_engine import load_string_graph, precompute_pagerank
from helix.core.drug_mapper import DrugTargetMapper
from helix.data.id_mapper import IDMapper
from helix.routers import search, swarm, drugs, graph, analysis

logging.basicConfig(level=logging.INFO, format="%(asctime)s %(name)s %(levelname)s %(message)s")
logger = logging.getLogger(__name__)


@asynccontextmanager
async def lifespan(app: FastAPI):
    # Save settings for access from routers
    app.state.settings = settings

    # Load PPI graph
    string_path = settings.string_data_path
    if Path(string_path).exists():
        logger.info("Loading STRING PPI graph from %s ...", string_path)
        app.state.ppi_graph = load_string_graph(string_path, settings.string_score_threshold)
        logger.info("Computing PageRank ...")
        app.state.pagerank = precompute_pagerank(app.state.ppi_graph)
    else:
        logger.warning("STRING data file not found at %s — graph endpoints will return errors. "
                       "Run: python -m helix.scripts.download_data", string_path)
        app.state.ppi_graph = None
        app.state.pagerank = None

    # Load DGIdb drug mapper
    dgidb_path = settings.dgidb_interactions_path
    if Path(dgidb_path).exists():
        logger.info("Loading DGIdb drug interactions from %s ...", dgidb_path)
        app.state.drug_mapper = DrugTargetMapper(dgidb_path)
    else:
        logger.warning("DGIdb file not found at %s — drug lookups will be empty. "
                       "Run: python -m helix.scripts.download_data", dgidb_path)
        app.state.drug_mapper = None

    # Load ID mapper
    id_mapper = IDMapper()
    id_map_path = settings.uniprot_id_map_path
    if Path(id_map_path).exists():
        logger.info("Loading ID mappings from %s ...", id_map_path)
        id_mapper.load(id_map_path)
    elif app.state.ppi_graph is not None:
        logger.info("No ID mapping file — building identity map from graph nodes")
        id_mapper.build_from_graph(app.state.ppi_graph)
    app.state.id_mapper = id_mapper

    logger.info("HELIX startup complete")
    yield
    logger.info("HELIX shutting down")


app = FastAPI(
    title="HELIX",
    description="Swarm-Based Drug Repurposing via Protein Interaction Network Traversal",
    version="0.1.0",
    lifespan=lifespan,
)

app.add_middleware(
    CORSMiddleware,
    allow_origins=["http://localhost:5173", "http://localhost:5050", "http://localhost:3000"],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)

app.include_router(search.router, prefix="/api")
app.include_router(swarm.router, prefix="/api")
app.include_router(drugs.router, prefix="/api")
app.include_router(graph.router, prefix="/api")
app.include_router(analysis.router, prefix="/api")


@app.get("/health")
async def health_check():
    return {"status": "ok", "service": "helix"}


# Serve React build in production
static_dir = os.path.join(os.path.dirname(__file__), "static")
if os.path.isdir(static_dir):
    app.mount("/", StaticFiles(directory=static_dir, html=True), name="static")
