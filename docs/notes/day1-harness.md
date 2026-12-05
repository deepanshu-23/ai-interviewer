- My System receives a job description , the candidates resume ,the project repo folders and git history , the questions and the candidate answers while interview , and the build results..
  
- It must eventually return a ranking of the candidates according to the job description and their ranking level with an appropriate reason, a brief before each interview , a suggested q each turn , feedback on each answer , live notes and a final report (verdict , levels , evidence)

- Evidence means something real that backsup a claim..

Intro to Large Language Models - Andrej Karpathy
-an llm model is in 2 parts , 1 is training to get a base model , another is fine tuning , internet scraping is done and that is passed through loss compression to get our base model , fine tuning is basically feeding qs and their ans too to tell the llm how to ans qs , 1st stage needs quantity while 2nd quality and how the first is costly thus less frequent while 2nd is much cheaper so companies do it frequently..

-it just predicts the next word acc to its data , like we had in the first stage above , we can also feed in data files / audio/ image to make use and process and ans acc to it 

-it also can use various tools , to create images , to calculate , to bing search something , etc

-then there are basically 2 systems , 1 being already known things / intuition based , while the 2nd is by thinking and seeing possibilities we come up with things , the llms work as system 1 

-then prompt injection , data poisioning , jailbreak etc was mentioned that how it has flaws

how it helps in our case - we can only tune a base model , to make it not come up with things of its own thats not part of the build/code we ask for evidence , we can use plain code as tools , as llm just answers quickly from patterns and doesnt think , we require rules to give the final verdict , author / not author / inconclusive, also to avoid prompt injection , our llm should just take info from the texts and just use our rules as instructions.
