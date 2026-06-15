# AI Recruitment System

An AI-powered recruitment assistant that parses CVs, extracts skills and experience, scores candidates against job descriptions, and provides an HR chatbot.

## Project Structure

```
ai-recruitment-system/
│
├── app.py                      # Main Streamlit UI entry point
│
├── web/
│   ├── utils.py                # Core parsing, scoring, and pipeline
│   ├── components.py           # Streamlit UI components
│   └── uploader.py             # File upload and indexing
│
├── src/
│   ├── agents/
│   │   └── hr_chat_agent.py    # HR chatbot logic
│   ├── embeddings/
│   │   └── embedder.py         # Sentence transformer embeddings
│   ├── ingestion/
│   │   └── resume_loader.py    # PDF/DOCX file loader
│   ├── llm/
│   │   └── reasoner.py         # Ollama LLM integration
│   ├── processing/
│   │   └── chunker.py          # Text chunking
│   ├── retrieval/
│   │   └── retriever.py        # ChromaDB search
│   └── vectorstore/
│       └── store.py            # ChromaDB vector store
│
├── data/
│   ├── chroma_db/              # CV vector store (auto-created)
│   └── indexed_files.json      # Index state tracker (auto-created)
│
├── test_experience.py          # Unit tests for experience extraction
├── requirements.txt
└── README.md
```

## Setup

```bash
# 1. Create virtual environment
python -m venv .venv
.venv\Scripts\activate      # Windows
source .venv/bin/activate   # Mac/Linux

# 2. Install dependencies
pip install -r requirements.txt

# 3. Install and start Ollama
# Download from https://ollama.com/download/windows
ollama pull phi3
ollama serve

# 4. Run the app
streamlit run app.py
```

## Usage

### Upload & Match Tab
1. Paste a job description in the sidebar
2. Upload PDF/DOCX resumes
3. Click "Analyze Candidates"

### Process Folder Tab
- Enter a folder path to batch process all CVs in it

### Connect CVs Tab
- Index CVs once for the HR chatbot to search

### HR Chatbot Tab
- Ask questions like:
  - "Who has Python skills with 3+ years experience?"
  - "Give me network engineers"
  - "Rank all candidates by experience"

## Running Tests

```bash
python -W ignore test_experience.py
```

## How Scoring Works

| Component        | Weight |
|-----------------|--------|
| Skill match     | 40%    |
| Experience      | 20%    |
| Semantic match  | 25%    |
| Role match      | 15%    |

Scores: **Hire** ≥72 | **Consider** ≥50 | **Reject** <50

## Adding New Skills

Edit `SKILL_TAXONOMY` in `web/utils.py`:
```python
"your_skill": [r"\byour_skill\b", r"\balias\b"],
```