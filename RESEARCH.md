## How interviewers evaluate candidate projects today, and what tools and AI interviewers exist.

They evaluate manually as far as me any my friends have experienced in the interview rounds of companies in on campus internship drive.
Some tools and AI interviewers include - HackerRank Chakra - it gives a task in a real repo to the candidate and watches his/her actions and scores him/her on it.
CodeSignal - it asks followups as well and scores skills from 1 to 5.
CodeSubmit Sentinel - Reads the candidate's take-home code on its own and then asks about it by voice.


## What each does well and where it fails.

Well,Fails:
HackerRank - It gives a real, live coding task , but there is a worry cause of a maybe AI bias.
CodeSignal - Same rules for everyone are there , but it doesn't asks for own projects.
Sentinel - It asks about the person's own code , but only take-home code is allowed.


## Methods you studied for understanding code, choosing questions and judging answers, and why you chose or rejected them.

AI as a judge - It favours longer answers , and thus may influence the results while scoring multiple candidates , thus rejected and only small checks on each point are done by the AI and the fixed rules give the verdict.
BM25 - Its used to word search and find the code behind a question.
Tree-sitter - Its used to split code into functions.
Keyword matching - It only looked for words in the candidates answer and matched it with the actual answer , thus had risk of potential not author as author and thus rejected.
Choosing questions - The system picks functions that do a lot or are used by many other parts , picks past changes from the git history because an author remembers those better.