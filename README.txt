# AI-Act-Assistent

An AI assistant that answers questions about the EU Artificial Intelligence Act (Regulation (EU) 2024/1689).
It uses Retrieval-Augmented Generation (RAG): 
the official text of the regulation is split into about 800 sections (articles, recitals and annexes) 
and stored in a searchable index built with the multilingual BGE-M3 embedding model. 
When a user asks a question, the assistant finds the most relevant passages and uses a language model to write an answer that cites the exact articles it relies on. 
The goal is quick, reliable and traceable answers about the AI Act for compliance teams, developers and anyone else affected by it, 
without having to read the full regulation.