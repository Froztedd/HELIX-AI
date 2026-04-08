import React, { useState } from "react";

interface SearchBarProps {
  onSearch: (disease: string) => void;
  disabled?: boolean;
}

export default function SearchBar({ onSearch, disabled = false }: SearchBarProps) {
  const [value, setValue] = useState("");

  function handleSubmit(e: React.FormEvent) {
    e.preventDefault();
    const trimmed = value.trim();
    if (trimmed) onSearch(trimmed);
  }

  return (
    <form className="search-bar" onSubmit={handleSubmit}>
      <input
        type="text"
        className="search-input"
        placeholder="Enter disease or gene (e.g. Alzheimer's Disease, BRCA1)"
        value={value}
        onChange={(e) => setValue(e.target.value)}
        disabled={disabled}
        aria-label="Disease or gene search"
      />
      <button type="submit" className="search-button" disabled={disabled || !value.trim()}>
        Run Swarm
      </button>
    </form>
  );
}
