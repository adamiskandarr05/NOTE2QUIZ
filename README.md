# note2quiz

Turns course notes into practice questions and shows the pages that support the answers.

## Problem statement

Students need practice questions to check what they understand. Writing clear questions, correct answers and useful wrong options takes time. note2quiz creates draft questions from selected course notes and keeps the passages that support the answers.

Students answer before seeing the key and supporting passage. Teachers can edit, accept or reject drafts. Basic format and source checks help find errors, but the questions still need review.

The planned features include separate Student and Teacher accounts, saved quiz marks and optional links to related reading.

The first version supports English PDFs with selectable text across different subjects. The 30-question quality evaluation is planned for later work.

## Evidence of the problem

- Writing textbook self-test questions takes time and resources, which can limit their availability. [Steuer et al., 2021](https://arxiv.org/abs/2110.04123).
- Writing good questions requires training and experience. Question variety, feedback and evaluation remain important issues. [Kurdi et al., 2020](https://doi.org/10.1007/s40593-019-00186-y).

## Related work

- [Quizlet Practice Tests](https://help.quizlet.com/hc/en-us/articles/25946589648013-Studying-with-Practice-Tests) already creates questions from notes. This project will build and test its own question-writing and review steps.
- [Steuer et al., 2021](https://arxiv.org/abs/2110.04123) selects textbook content and writes questions. This project also checks answer options, supports teacher review and saves quiz marks.
- [SciQ, Welbl et al., 2017](https://aclanthology.org/W17-4413/) provides science questions and supporting passages. It is a fixed question set and does not create questions from a student's chosen notes.
- [NotebookLM source discovery](https://blog.google/innovation-and-ai/models-and-research/google-labs/notebooklm-discover-sources/) recommends related web sources. note2quiz's first reading feature uses a selected list of public links and can focus on questions answered incorrectly.

## Engineering gap

The main task is to connect generated questions to their source pages and check them before use. Student practice and teacher review need separate screens so students can answer without seeing the key first.

## Objectives

- **O1:** Design a way to find relevant passages in the selected course notes and keep their file names and page numbers.
- **O2:** Develop student quizzes and teacher review, with question checks, saved marks and optional related reading.
- **O3:** Evaluate question quality, source support, account access, privacy, saved marks, reading relevance, time and cost.

## Target users

Undergraduate students revising their courses and teachers or tutors preparing practice questions.

## Data sources

- [Think Python, second edition](data/think_python_2e.pdf), Allen B. Downey. [Original PDF](https://greenteapress.com/thinkpython2/thinkpython2.pdf).
- [Teamwork in Business](data/teamwork_in_business.pdf), Chapter 1 of Fundamentals of Business, fourth edition, Ron Poff. [Original PDF](https://vtechworks.lib.vt.edu/bitstreams/38bd0a78-433e-4d0e-aa83-e0e0ff9b9b82/download).
- [The Foundations of Business](data/foundations_of_business.pdf), Chapter 2 of the same book. [Original PDF](https://vtechworks.lib.vt.edu/bitstreams/a72a10fa-9658-4452-b33d-af42eecacd98/download).

These are initial test documents. Other permitted course documents can be added. See [source details, licences and PDF reading notes](data/README.md).

## Lab documents

- [Week 1 project scope](docs/week1_project_scope.md)
- [Group observation sheet](docs/week1_observation_sheet.md)
- [Group system map](docs/week1_system_map.png)
- [Week 2 requirements](docs/week2_requirements.md)
- [Week 2 evaluation criteria](docs/week2_evaluation_criteria.md)
- [Week 2 architecture diagram](docs/week2_architecture_v1.png)
- [Week 2 architecture decisions and traceability](docs/week2_architecture_decisions.md)
- [Week 3 pipeline notebook](notebooks/week3_pipeline.ipynb)
- [Week 3 data inventory](docs/week3_data_inventory.md)
- [Week 3 pipeline diagram](docs/week3_pipeline_diagram.png)
- [Week 3 pipeline decisions](docs/week3_pipeline_decisions.md)
- [Week 4 quality notebook](notebooks/week4_quality.ipynb)
- [Week 4 data quality report](docs/week4_data_quality_report.md)
- [Week 4 filtered passages](data/prepared_chunks_clean.jsonl)
- [Week 5 model selection decision record](docs/week5_model_selection_decision_record.md)
- [Week 5 test items](evaluation/week5_private_eval.json)
- [Week 5 evaluation results](evaluation/week5_evaluation_results.csv)
- [Week 5 model selection notebook](notebooks/week5_model_selection.ipynb)
- [Week 6 integration report](docs/week6_integration_report.md)
- [Week 6 question service](src/ai_service.py)
- [Week 6 prompts](prompts)
- [Week 6 settings, policies and checks](config)
- [Week 6 security cases](evaluation/week6_security_cases.json)
- [Week 6 integration notebook](notebooks/week6_ai_integration.ipynb)
- Week 6 results: [prompt comparison](evaluation/week6_prompt_context_comparison.csv), [security tests](evaluation/week6_security_tests.csv) and [integration results](evaluation/week6_integration_results.csv)
- [Week 6 version bundle](config/integration_bundle_v1.json)

## Weekly progress

| Week | Focus | Deliverable | Status |
|---|---|---|---|
| W1 | Project scope and repository setup | Scope, README, group observation sheet and system map | Complete |
| W2 | Requirements, evaluation and design | Requirements, evaluation criteria, architecture and decisions | Complete |
| W3 | PDF data preparation | Notebook, inventory, diagram, decisions and prepared exports | Complete |
| W4 | Data quality review | Notebook, filtered passages, checks, coverage and report | Complete |
| W5 | Model selection | Decision record, 10 test items, results and notebook | Complete, decision is HOLD |
| W6 | AI integration | Question service, prompts, checks, test results and report | Complete for practice passages |

Lab 4 puts question generation on hold because the Python PDF text needs repair. The [21 filtered teamwork passages](data/prepared_chunks_clean.jsonl) and matching [notebook file](data/chunks_clean.pkl) are for inspection. After repair, later work should use the rerun Week 4 files, not the original Week 3 data. See the Week 4 report.

Lab 5 tested Gemini 3.5 Flash-Lite and Qwen3 4B on the same 10 practice items. Both scored 8/10, below the 9/10 limit, so the decision is HOLD. Gemini is preferred for further testing only. See the [Week 5 decision record](docs/week5_model_selection_decision_record.md).

Lab 6 connects Gemini 3.5 Flash-Lite to a reusable question service. With the V2 prompt it scored 10/10 on the same 10 practice items and passed 5/5 security cases. These items were also used to improve the prompt, so this does not show general quality. The course PDFs are still on hold. See the [Week 6 report](docs/week6_integration_report.md).

To use the service, install `requirements.txt`, set the `GEMINI_API_KEY` environment variable and call `query_ai_service` in [src/ai_service.py](src/ai_service.py). The key is never saved in this repository.

Still to do:

- Repair the joined words in the Python PDF text and rerun the Week 4 checks.
- Find passages in the selected notes and send them to the service (Topic 7).
- Run the planned 30-question evaluation on new items.
