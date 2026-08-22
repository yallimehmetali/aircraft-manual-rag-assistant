# AeroAssist

AeroAssist is a local **Retrieval-Augmented Generation (RAG)** application designed to search aircraft technical manuals and provide source-grounded technical answers.

The project combines PDF processing, technical metadata extraction, local embeddings, hybrid information retrieval, SQLite storage, and a locally running Large Language Model through **Microsoft Foundry Local**.

Instead of manually searching through large aircraft technical documents, users can ask natural-language questions and receive answers together with the manual, ATA reference, aircraft system, PDF page, and retrieval information supporting the response.

---

## Project Objective

Aircraft technical documentation can contain hundreds or thousands of pages distributed across different manuals and ATA chapters.

Finding a specific piece of information manually can therefore be time-consuming.

AeroAssist was developed to simplify this process by creating a local AI-assisted technical manual search system.

For example, a user can ask:

```text
What are the main functions of the aircraft fuel system?
```

AeroAssist searches the indexed technical manuals, identifies the most relevant sections, and generates an answer using the retrieved documentation.

The application also shows where the information was found.

Example:

```text
File        : 28___090.PDF
Manual Type : AMM
ATA         : 28-00-00
System      : Fuel
PDF Page    : 14
Score       : 0.68
```

---

# Main Features

AeroAssist includes:

* Multi-PDF aircraft manual discovery
* Automatic PDF processing
* PDF text extraction
* Manual type classification
* ATA chapter detection
* Aircraft system classification
* Section classification
* Technical text cleaning
* Text chunking
* Local embedding generation
* SQLite-based knowledge storage
* Semantic retrieval
* Keyword retrieval
* Hybrid retrieval scoring
* Natural-language query normalization
* Retrieval confidence filtering
* No-answer detection
* Local LLM integration
* English technical answer generation
* Source attribution
* Manual, ATA, system, and PDF page references
* LLM repetition filtering
* `<think>` output cleaning
* Terminal interface
* Streamlit graphical interface
* Retrieval evaluation tools
* No-answer evaluation
* Diagnostic retrieval tools
* Automated regression testing

---

# System Architecture

The overall AeroAssist workflow is:

```text
Aircraft Technical Manuals
            │
            ▼
       PDF Discovery
            │
            ▼
       Text Extraction
            │
            ▼
 Manual / ATA / System
      Classification
            │
            ▼
       Text Cleaning
            │
            ▼
          Chunking
            │
            ▼
   Embedding Generation
            │
            ▼
    SQLite Knowledge Base
            │
            ▼
    User Technical Question
            │
            ▼
     Query Normalization
            │
            ▼
      Query Embedding
            │
            ▼
       Hybrid Retrieval
       ┌─────┴─────┐
       │           │
    Semantic    Keyword
    Similarity   Matching
       │           │
       └─────┬─────┘
             ▼
      Retrieval Score
             │
             ▼
      Confidence Check
        ┌────┴────┐
        │         │
    Reliable   Not Reliable
        │         │
        ▼         ▼
    Local LLM   No Answer
        │
        ▼
    Output Cleaning
        │
        ▼
 Final Answer + Sources
```

---

# Retrieval-Augmented Generation

AeroAssist uses a **Retrieval-Augmented Generation (RAG)** architecture.

Instead of allowing the language model to answer directly from its pretrained knowledge, AeroAssist first retrieves relevant information from the available aircraft technical manuals.

The retrieved technical content is then supplied to the local language model as context.

The process can be summarized as:

```text
Question
   ↓
Query normalization
   ↓
Manual retrieval
   ↓
Confidence filtering
   ↓
Relevant manual content
   ↓
Local LLM
   ↓
Technical answer
   ↓
Manual references
```

This architecture improves traceability because every generated answer can be associated with the source documentation used by the system.

---

# Document Processing

Before technical questions can be answered, aircraft manuals are converted into a searchable knowledge base.

The document-processing pipeline performs:

```text
PDF
 ↓
Page extraction
 ↓
Technical classification
 ↓
Text cleaning
 ↓
Chunking
 ↓
Embedding generation
 ↓
SQLite storage
```

Each searchable chunk contains technical text together with metadata.

Stored metadata can include:

* File name
* Manual type
* ATA chapter
* ATA code
* Aircraft system
* Section type
* Section title
* PDF page
* Chunk index
* Embedding vector

---

# Manual Discovery

Aircraft technical manuals are stored under:

```text
documents/manuals/
```

The directory can contain multiple manual categories:

```text
documents/manuals/
│
├── amm/
├── wdm/
├── cmm/
├── fim/
├── tsm/
├── ssm/
├── training/
└── other/
```

AeroAssist is designed as a **general aircraft technical manual retrieval system** and is not restricted to a single manual type.

The quality of retrieval depends on the available documentation and the structure of the processed PDF files.

---

# ATA and Technical Classification

During document processing, AeroAssist attempts to identify technical metadata including:

```text
Manual Type
ATA Chapter
ATA Code
Aircraft System
Section Type
Section Title
```

Examples:

```text
ATA 11 → Placards and Markings
ATA 21 → Air Conditioning
ATA 28 → Fuel
ATA 49 → Auxiliary Power Unit
```

This information is stored with each searchable chunk and later displayed with the retrieved source.

---

# Embeddings

AeroAssist uses a local embedding model to convert technical text into numerical vector representations.

Current embedding model:

```text
qwen3-embedding-0.6b
```

Embeddings are generated for both:

* Aircraft manual chunks
* User retrieval queries

This allows AeroAssist to retrieve technically related information even when the wording of the user's question is different from the wording used in the manual.

---

# Query Normalization

Natural-language questions often contain expressions that provide little value during technical retrieval.

For example:

```text
Where can I find information about fuel system components?
```

can internally be simplified to:

```text
fuel system components
```

The normalized version is used only during retrieval.

The original question is preserved and sent to the local language model during answer generation.

This improves retrieval while allowing users to interact with AeroAssist naturally.

---

# Hybrid Retrieval

AeroAssist does not rely only on vector similarity.

The retrieval system combines multiple signals:

```text
Semantic Similarity
        +
Keyword Relevance
        -
Noise Penalty
        =
Final Retrieval Score
```

Semantic retrieval helps identify passages with similar meaning.

Keyword retrieval is particularly useful for exact technical expressions such as:

```text
fuel
APU
connector
wire
pin
component
inspection
placard
```

Combining semantic and keyword information improves retrieval reliability for technical aircraft documentation.

---

# Retrieval Confidence

Not every retrieved result should automatically be passed to the language model.

AeroAssist therefore uses a minimum retrieval-confidence threshold.

Current configuration:

```python
MINIMUM_RETRIEVAL_SCORE = 0.6000
```

The same global threshold is currently applied to all indexed manual types.

If no result reaches the threshold, the LLM is not called.

Instead, AeroAssist returns:

```text
The available manual collection does not contain enough reliable
information to answer this question.
```

This reduces unsupported technical responses.

The `0.6000` threshold is specific to the current project configuration and may require recalibration if the document collection, embedding model, or retrieval algorithm changes.

---

# Local Language Model

Final answers are generated using a language model running locally through **Microsoft Foundry Local**.

The model receives:

```text
System instructions
        +
Retrieved manual text
        +
Original user question
```

The model is instructed to:

* Answer in English
* Use only the retrieved manual information
* Preserve aircraft technical terminology
* Avoid unsupported information
* Avoid unnecessary repetition
* Return only the final technical answer

The configured chat model can be changed in:

```text
src/llm_service.py
```

---

# Output Cleaning

Local language models can occasionally produce unwanted content such as:

```text
<think>
...
</think>
```

or repeated sentences.

AeroAssist contains an output-cleaning layer that:

* Removes `<think>` blocks
* Removes remaining thinking tags
* Normalizes whitespace
* Detects repeated sentences
* Removes highly similar repeated content
* Reduces repeated clauses

Only the cleaned final response is shown to the user.

---

# No-Answer Behavior

One of the main design decisions in AeroAssist is allowing the system to refuse to answer when the available technical documentation is not sufficiently relevant.

```text
Question
   ↓
Retrieval
   ↓
Top Result Score
   ↓
Score ≥ 0.6000?
   │
 ┌─┴─┐
 │   │
YES  NO
 │   │
 ▼   ▼
LLM  No Answer
```

This prevents the language model from being used when the retrieval system cannot find a sufficiently reliable manual source.

---

# SQLite Knowledge Base

AeroAssist uses SQLite for local knowledge storage.

Default database:

```text
data/aeroassist.db
```

The database contains three main information layers.

## Manuals

Stores document-level information such as:

* File name
* Relative path
* Manual type
* Aircraft model
* Revision
* File hash
* File size
* Page count
* Processing status

## Manual Pages

Stores page-level information such as:

* Page number
* Extracted text
* ATA information
* Aircraft system
* Section information
* Classification results

## Manual Chunks

Stores searchable technical segments including:

* Manual reference
* Page reference
* Chunk index
* ATA metadata
* System metadata
* Section metadata
* Technical text
* Word count
* Embedding vector

---

# Automatic Manual Processing

AeroAssist automatically discovers PDF files placed in the manual directory.

During processing, file paths and hashes are used to determine whether a document:

* Is new
* Has changed
* Has already been processed

Previously completed and unchanged documents can be skipped automatically.

This prevents unnecessary PDF processing and embedding generation.

---

# Project Structure

```text
AeroAssist/
│
├── app.py
├── README.md
├── requirements.txt
│
├── src/
│   ├── __init__.py
│   ├── config.py
│   ├── chunker.py
│   ├── document_loader.py
│   ├── embedding_service.py
│   ├── llm_service.py
│   ├── manual_classifier.py
│   ├── manual_database.py
│   ├── manual_retriever.py
│   ├── manual_rag_config.py
│   ├── manual_rag_service.py
│   └── prompt_builder.py
│
├── scripts/
│   ├── __init__.py
│   │
│   ├── aeroassist.py
│   ├── discover_manuals.py
│   ├── process_all_manuals.py
│   ├── process_manual_pages.py
│   ├── process_manual_chunks.py
│   ├── audit_manual_database.py
│   │
│   ├── diagnostic_manual_search.py
│   ├── evaluate_manual_retrieval.py
│   ├── evaluate_no_answer.py
│   ├── final_regression_test.py
│   ├── test_manual_retrieval.py
│   └── test_manual_qa.py
│
├── data/
│   └── aeroassist.db
│
└── documents/
    └── manuals/
        ├── amm/
        ├── wdm/
        ├── cmm/
        ├── fim/
        ├── tsm/
        ├── ssm/
        ├── training/
        └── other/
```

The `scripts` directory contains both normal application utilities and development/testing utilities.

---

# Requirements

Recommended environment:

```text
Windows
Python 3.12
Microsoft Foundry Local
```

---

# Installation

## 1. Create a virtual environment

```powershell
python -m venv .venv
```

## 2. Activate the virtual environment

```powershell
.\.venv\Scripts\Activate.ps1
```

## 3. Install dependencies

```powershell
python -m pip install -r requirements.txt
```

The `.venv` directory itself does not need to be distributed with the project.

---

# Microsoft Foundry Local

AeroAssist requires Microsoft Foundry Local for local embedding and language-model execution.

Check the Foundry Local installation:

```powershell
foundry --help
```

Display available models:

```powershell
foundry model list
```

AeroAssist communicates with Foundry Local through its Python SDK.

---

# Adding Technical Manuals

Authorized PDF files should be placed under:

```text
documents/manuals/
```

Example:

```text
documents/manuals/
│
├── amm/
│   └── aircraft_manual.pdf
│
├── wdm/
│   └── wiring_manual.pdf
│
└── cmm/
    └── component_manual.pdf
```

Only documents that the user is authorized to store and process should be used.

---

# Discovering Manuals

To check which PDF files are detected:

```powershell
python -m scripts.discover_manuals
```

---

# Processing Manuals

After adding or modifying PDFs:

```powershell
python -m scripts.process_all_manuals
```

The processing pipeline performs:

```text
PDF Discovery
      ↓
File / Hash Check
      ↓
Page Extraction
      ↓
Classification
      ↓
Chunking
      ↓
Embedding Generation
      ↓
SQLite Storage
```

---

# Database Audit

To check the processed knowledge base:

```powershell
python -m scripts.audit_manual_database
```

The audit checks information such as:

* Manual processing status
* Extracted pages
* Generated chunks
* Stored embeddings

---

# Running AeroAssist

## Graphical Interface

The primary interface is built with Streamlit.

Run:

```powershell
python -m streamlit run app.py
```

The application opens in a web browser.

The main workflow is intentionally simple:

```text
AeroAssist
    ↓
Technical Question
    ↓
Technical Answer
    ↓
Manual Sources
```

The source section shows information such as:

```text
Document
Manual Type
ATA
System
PDF Page
Retrieval Score
```

The retrieved manual text can also be expanded for verification.

---

# Terminal Interface

A terminal version is also provided.

Run:

```powershell
python -m scripts.aeroassist
```

Both the terminal and Streamlit interfaces use the same RAG service:

```text
src/manual_rag_service.py
```

---

# Testing and Validation

AeroAssist includes multiple testing and diagnostic tools.

These scripts were used during development to validate different parts of the RAG architecture.

---

## Diagnostic Retrieval Search

Run:

```powershell
python -m scripts.diagnostic_manual_search
```

This allows retrieval results to be inspected without involving the language model.

It displays information such as:

* Final retrieval score
* Semantic score
* Keyword score
* Noise penalty
* Manual type
* ATA reference
* PDF page
* Source file
* Retrieved text

This is useful for determining whether an incorrect result originates from the retrieval stage or from answer generation.

---

## Retrieval Evaluation

Run:

```powershell
python -m scripts.evaluate_manual_retrieval
```

This evaluates whether AeroAssist retrieves the expected technical source for predefined questions.

The evaluation checks metrics including:

* Top-1 Accuracy
* Top-3 Accuracy
* Top-5 Accuracy
* Mean Reciprocal Rank (MRR)

During development, the retrieval evaluation set achieved:

```text
Top-1 Accuracy : 100%
Top-3 Accuracy : 100%
Top-5 Accuracy : 100%
MRR            : 1.000
```

These results apply only to the project's internal evaluation dataset and should not be interpreted as universal accuracy for all aircraft documentation.

---

## No-Answer Evaluation

Run:

```powershell
python -m scripts.evaluate_no_answer
```

This test compares questions that can be answered using the available manuals with questions for which sufficient information is not available.

During threshold calibration, the evaluation produced approximately:

```text
Lowest answerable score    : 0.6399
Average answerable score   : 0.7515

Highest unanswerable score : 0.5887
Average unanswerable score : 0.4403
```

The final system uses:

```python
MINIMUM_RETRIEVAL_SCORE = 0.6000
```

as a global retrieval threshold.

The value was selected to maintain separation between the tested answerable and unanswerable cases while supporting a broader range of manual queries.

---

## Manual Retrieval Test

Run:

```powershell
python -m scripts.test_manual_retrieval
```

This script can be used to verify that the retrieval pipeline correctly returns relevant manual chunks before LLM generation.

---

## Manual Question-Answer Test

Run:

```powershell
python -m scripts.test_manual_qa
```

This checks the complete process:

```text
Question
   ↓
Retrieval
   ↓
Prompt Generation
   ↓
Local LLM
   ↓
Answer
   ↓
Sources
```

---

# Final Regression Test

The complete AeroAssist v1.0 pipeline can be checked using:

```powershell
python -m scripts.final_regression_test
```

The regression suite verifies critical scenarios including:

* AMM-based retrieval
* WDM-based retrieval
* ATA selection
* Source-file selection
* Retrieval confidence
* No-answer behavior
* End-to-end local LLM generation
* Source attribution

The final project version successfully passed the regression test suite.

Expected final result:

```text
AEROASSIST v1.0 REGRESSION: PASS
```

---

# Example Questions

Examples include:

```text
What are the main functions of the aircraft fuel system?
```

```text
What is the purpose of the Auxiliary Power Unit?
```

```text
Where can I find information about fuel system components?
```

```text
Where can I find the wiring, connector and pin connections
for the fuel system components?
```

Results depend on the documentation currently indexed in the AeroAssist knowledge base.

---

# Typical Usage Workflow

```text
1. Add authorized PDF manuals
              ↓
2. Process the documents
              ↓
3. Audit the database
              ↓
4. Run validation if required
              ↓
5. Start AeroAssist
              ↓
6. Ask technical questions
              ↓
7. Review answers and source references
```

Main commands:

```powershell
python -m scripts.process_all_manuals
```

```powershell
python -m scripts.audit_manual_database
```

```powershell
python -m scripts.final_regression_test
```

```powershell
python -m streamlit run app.py
```

---

# Design Decisions

Several important design decisions were made during development.

## Local-First Architecture

AeroAssist was designed to process technical documentation locally instead of depending on an external AI API.

## Source-Grounded Answers

The local LLM receives retrieved manual content before generating a response.

## Confidence-Based No-Answer

If retrieval confidence is insufficient, the language model is not used.

## Hybrid Retrieval

Semantic similarity and keyword information are combined to improve retrieval of technical aircraft terminology.

## Query Normalization

Conversational search phrases can be removed from the retrieval query while preserving the original user question.

## Reusable RAG Service

The central pipeline is located in:

```text
src/manual_rag_service.py
```

Both the terminal interface and the Streamlit application use this same service.

## Independent Testing Layers

Retrieval, no-answer behavior, end-to-end QA, and the complete application pipeline can be tested independently.

This makes system errors easier to isolate.

---

# Current Limitations

AeroAssist v1.0 is a working prototype and has several limitations.

## Complex Technical Graphics

Text-based PDF extraction cannot fully interpret:

* Wiring diagrams
* Schematics
* Engineering drawings
* Complex tables
* Graphical procedures
* Images

## Document Formatting

Different aircraft manuals may use different structural conventions.

Automatic classification may therefore perform differently across document collections.

## Confidence Calibration

The current global threshold was calibrated using the available project evaluation dataset.

A significantly larger document collection may require recalibration.

## Local Model Performance

Answer quality and response time depend on:

* Selected Foundry Local model
* Available CPU/GPU resources
* Retrieved context quality
* Document quality
* Prompt configuration

## Evaluation Dataset

Current test results are based on a limited project-specific dataset.

A larger and more diverse technical question set would provide stronger evaluation results.

---

# Future Improvements

Potential future developments include:

* Structure-aware chunking
* BM25 search
* Dedicated reranking models
* Reciprocal Rank Fusion
* Aircraft-model filtering
* Manual-type filtering
* Improved ATA intent detection
* Better technical table extraction
* Diagram understanding
* Wiring diagram parsing
* Component relationship extraction
* Interactive document navigation
* Larger automated evaluation datasets

A future avionics-oriented extension could represent wiring documentation visually:

```text
Aircraft System
      ↓
Component
      ↓
Connector
      ↓
Pin
      ↓
Wire
      ↓
Destination Component
      ↓
Destination Pin
```

This could make complex aircraft wiring documentation easier to navigate and understand.

---

# Technology Stack

AeroAssist currently uses:

```text
Python 3.12
Streamlit
Microsoft Foundry Local
Qwen Embedding Model
Local Language Model
SQLite
PyPDF
NumPy
```

The project demonstrates concepts including:

* Retrieval-Augmented Generation
* Large Language Models
* Embeddings
* Vector similarity
* Semantic retrieval
* Keyword retrieval
* Hybrid search
* Prompt engineering
* Natural-language processing
* Query preprocessing
* PDF processing
* SQLite databases
* Metadata extraction
* Local AI inference
* Automated testing

---

# Privacy and Document Handling

AeroAssist is designed to process technical documentation locally.

During normal operation, manual content does not need to be sent to an external AI API.

Users are responsible for ensuring that documents processed by AeroAssist comply with applicable:

* Company policies
* Manufacturer restrictions
* Copyright requirements
* Confidentiality requirements
* Information-security policies

---

# Disclaimer

AeroAssist is an engineering information-retrieval prototype developed for learning, research, and technical assistance.

It is **not approved aircraft maintenance data** and must not be treated as a replacement for official aircraft manufacturer documentation.

Any actual aircraft maintenance activity must always be performed using the latest approved technical documentation and applicable regulatory requirements.

---

# AeroAssist v1.0

The final AeroAssist v1.0 implementation includes:

```text
Multi-PDF discovery                  ✓
Automatic manual processing          ✓
PDF text extraction                  ✓
Manual classification                ✓
ATA classification                   ✓
Aircraft system classification       ✓
Technical text chunking              ✓
Local embedding generation           ✓
SQLite knowledge base                ✓
Semantic retrieval                   ✓
Keyword retrieval                    ✓
Hybrid retrieval                     ✓
Natural-language query normalization ✓
Global confidence filtering          ✓
No-answer detection                  ✓
Microsoft Foundry Local integration  ✓
Local LLM answer generation          ✓
English technical answers            ✓
LLM output cleaning                  ✓
Source attribution                   ✓
PDF page references                  ✓
Terminal interface                   ✓
Streamlit interface                  ✓
Retrieval evaluation                 ✓
No-answer evaluation                 ✓
Diagnostic retrieval                 ✓
End-to-end QA testing                ✓
Final regression testing             ✓
```

**AeroAssist v1.0 represents a working and tested local RAG prototype for aircraft technical manual information retrieval and source-grounded question answering.**
