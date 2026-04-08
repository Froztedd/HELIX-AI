from pydantic_settings import BaseSettings


class Settings(BaseSettings):
    # Data paths
    string_data_path: str = "data/string_filtered.parquet"
    dgidb_interactions_path: str = "data/dgidb_interactions.tsv"
    uniprot_id_map_path: str = "data/9606.protein.aliases.v12.0.txt.gz"

    # Graph settings (Tier 1)
    string_score_threshold: int = 700
    max_seed_nodes: int = 15
    max_visual_nodes: int = 500
    visual_subgraph_hops: int = 2

    # Swarm settings (Tier 1)
    swarm_agents_per_type: int = 10
    agent_max_steps: int = 50
    agent_restart_prob: float = 0.15
    convergence_min_types: int = 3
    convergence_min_visits: int = 3

    # External APIs — Tier 1
    open_targets_api: str = "https://api.platform.opentargets.org/api/v4/graphql"
    uniprot_api_base: str = "https://rest.uniprot.org/uniprotkb"
    string_api_base: str = "https://string-db.org/api"
    dgidb_api_base: str = "https://dgidb.org/api/v2"

    # External APIs — Tier 2 (LLM + RAG)
    gemini_api_key: str = ""
    gemini_model: str = "gemini-2.5-flash"
    pubmed_api_key: str = ""             # Free key for higher rate limits
    pubmed_api_base: str = "https://eutils.ncbi.nlm.nih.gov/entrez/eutils"
    max_pubmed_results: int = 20

    # Server
    host: str = "0.0.0.0"
    port: int = 8000
    environment: str = "development"

    model_config = {"env_file": ".env", "env_file_encoding": "utf-8"}


settings = Settings()
