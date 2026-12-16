# Customer Support Chatbot from your help pages

Customers get an answer with its source page from your help centre, or a plain "not in the docs" when the pages do not say.

**Measured on 30 questions, sample data**

| Result | Before | After |
|---|---:|---:|
| Correct answers | 7 | 20 |
| Correct refusals | 0 | 10 |
| Wrong answers | 23 | 0 |

Reproduce: `pip install -r requirements.txt && python -m pytest -q`

## How it works

The sample data is a workspace-booking product with 20 help-centre pages.  
Before: the bot returns the first paragraph of the best keyword match.  
After: the bot ranks passages and shows an answer only when it quotes a full sentence from a retrieved page. Otherwise it says "not in the docs."  
The tests replay recorded sample replies offline and check each answer text and source page against the written questions.  
A "not in the docs" reply is the cue to pass the customer to a person. Your own reply source plugs into the adapter in `answer_bot.py`.  
Try it: `python answer_bot.py "What is the free cancellation cutoff?"` prints the answer and its source.

Built by Matt L. Python 3.11.
