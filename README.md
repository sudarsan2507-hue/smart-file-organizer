# Smart File Organizer

A local AI file organizer. Point it at a folder (your Downloads, say) and it sorts every new file
into a category folder by reading what the file says, not just its extension. Everything runs on
your machine: no cloud, no uploads.

## What it does

- **Watches a folder** and handles each new file as it lands.
- **Sorts by content.** PDFs, Word documents and text files are read and classified as
  Resume, Finance, Study, Projects or Personal. Images, videos, audio and archives are sorted by
  extension.
- **Two-stage classifier.** A keyword engine decides when the match is strong. When it is not,
  a sentence-embedding model (`all-MiniLM-L6-v2`) compares the text with each category.
- **Asks when unsure.** Files below the confidence threshold (0.65) go to a `Review` folder
  instead of being guessed.
- **Learns from you.** Move a file from one category folder to another and the organizer
  records the correction, boosts the keywords from that file, and uses them for the next file.
- **Semantic search.** Every organized document is embedded into a FAISS index, so you can
  search by meaning ("my internship offer letter") or find documents similar to one you have.
- **Optional summaries.** With [Ollama](https://ollama.com) running, each document gets a short
  summary from `llama3.2:3b`. Without it, everything else still works.
- **Safe by default.** Name collisions get a new name instead of overwriting, files over 50 MB
  are skipped, and deleted files are removed from the index.

## Setup

```bash
pip install -r requirements.txt
```

For summaries (optional):

```bash
ollama pull llama3.2:3b
```

## Usage

```bash
python main.py watch   <folder>                     # watch and auto-organize
python main.py search  <folder> "query" --top-k 5   # semantic search
python main.py similar <folder> <file> --top-k 5    # documents similar to a file
python main.py stats   <folder>                     # breakdown of the collection
python main.py reindex <folder> --with-summaries    # rebuild the search index
```

Organized files end up in category folders inside the watched folder:

```
<folder>/
  Resume/  Finance/  Study/  Projects/  Personal/
  Images/  Videos/  Audio/  Archives/  Documents/  Others/
  Review/          low-confidence files waiting for you
  .semantic_index/ FAISS index and metadata
```

## Running the test scripts

The `test_*.py` files are plain scripts, not a pytest suite. Run them from the repository root:

```bash
python test_learning.py          # corrections and keyword boosts
python test_metadata.py          # metadata extraction
python test_semantic_search.py   # FAISS index and search
python test_summary.py           # summaries (needs Ollama running)
```

`test_reader.py` and `test_pipeline.py` read a `test.txt` from the folder you run them in, so
put a sample text file there first.

## Project layout

| Path | What it holds |
|---|---|
| `main.py` | Command-line entry point for all commands |
| `watcher/` | Folder watcher (watchdog): new files, moves (corrections) and deletes |
| `core/pipeline.py` | Read, classify, extract metadata, summarize, move, index |
| `core/learning_memory.py` | Stores your corrections and turns them into keyword boosts |
| `core/semantic_index.py` | FAISS index for search and similar-document lookup |
| `ai/` | Content reader (PDF, DOCX, TXT), keyword, embedding, hybrid and summary engines |
| `config/categories.py` | Category keyword lists, easy to extend |
| `test_*.py` | Scripts that exercise each part of the pipeline |

## License

[MIT](LICENSE)
