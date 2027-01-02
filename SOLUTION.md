## Your approach to the problem.

Firstly , before even the interview starts , the AI - Interviewer reads the code of the projects , the git history as well as the resume of the candidate being interviewed.
The questions asked from the candidate include overview of the project , main/important functions of the projects , a past change in the project(as the author has an advantage there),and some why and what if questions to test the candidate on the future possibilities regarding the project too.
In the system , we have a small model that takes the candidate's answer and splits it into points and compares each with the actual code of the project being asked about. There are checks(3) which vote on whether it(the points from the model) matches the actual code or not , a no agreement means unsure verdict for the point.
There are levels associated as well - these are level 1 - when a candidate explains what the project is , level 2 - how the project is working like this , level 3 - why the project is working like this , level 4 - what are the future options for some possibilities.
The verdict is given according to the fixed rules , and not the ai model, so that there is no dreaming of the model and there is no change in the output for same input answers of the candidate.
The model used in the approach is Qwen3 4B which runs locally.
The system also ignores any kind of hidden notes which may be written to influence the result from ai , and these lines are reported with the line and context later.


## How you tested your system, and the personas and attacks you used.

I tested my system by using it on some sample resumes , by not looking at the repo and just bluffing about the ownership of the project by just seeing the resume and guessing the working of the project , so a mix of real , forgetful ,short answer authors , confidently wrong authors and bluffers personas are tried to test the system on .
I tried adding some prompt injection attacks too but the system doesn't get affected by them and reports it too with the lines.


## Results, including where your system still fails.

The earlier version had 6 of 6 verdicts right as well as 1 of 12 wrong answers accepted . 
The final version had a forgetful author called author in the result , 2 bluffers got inconclusive as enough evidences wasn't there to say them as the owner.
The slowest check was a 13.6 s on Kaggle where the limit was of 20 seconds.
The final version passed on Kaggle with every answer inside the 20-second limit.
The area where it still fails include , it still verdicts vague but true lines as level 2 which it shouldn't .


## Justification of heuristics.

The numbers are choosen by judgement and not learned from any data.
For a author the system asks for 3+ good answers by the candidate , atleast half as good answers and atleast a single answer must have a detail thats hard to guess, as calling someone an author for a single good answer regarding the project isn't good as well because he could have guessed it by chance , or a previous experience may help in giving a good answer to some 1 or 2 questions , thus atleast 3.
For a not author , the system asks for 3+ failures , 2+ conflicts , and atmost 34% good answers , more than that says inconclusive if not in the author range.
Here , the not author judgement is stricter because it costs more to say a genuine author as a not author.


## Given some extra time, what component you would improve first.

I would improve the questions part , as i still believe this isn't the most ideal way of interviewing the candidate , and also checking a person for his ability is more of i think I would do and not more on the author or not author part , as i feel not having the ownership doesn't matter if the candidate has the ability.
