"""Named skills and how each one shows up in real code. Used to check resume claims and job requirements."""
import re

from .code import code_evidence, commit_evidence

# skill: (words people write in a resume or job description, patterns that prove it in code or dependency files)
SKILLS = {
    "Python": (r"python", None), "JavaScript": (r"javascript|\bjs\b|es6", None), "TypeScript": (r"typescript", None),
    "Java": (r"\bjava\b", None), "Go": (r"\bgolang\b|\bgo\b(?=[ ,./)]*(lang|service|backend|or|and|,|\)|$))", None),
    "C++": (r"c\+\+|\bcpp\b", None), "Rust": (r"\brust\b", None),
    "React": (r"react(\.?js)?\b", r"from ['\"]react|\"react\"\s*:|require\(['\"]react"),
    "Next.js": (r"next\.?js", r"\"next\"\s*:|from ['\"]next/"),
    "Vue": (r"\bvue", r"\"vue\"\s*:|from ['\"]vue"), "Angular": (r"angular", r"@angular/"),
    "Node.js": (r"node(\.?js)?\b", r"\"express\"\s*:|require\(['\"]|\"node\"|process\.env|module\.exports"),
    "Express": (r"express(\.?js)?\b", r"\"express\"\s*:|require\(['\"]express|from ['\"]express"),
    "Django": (r"django", r"\bdjango\b"), "Flask": (r"flask", r"\bflask\b"), "FastAPI": (r"fast ?api", r"\bfastapi\b"),
    "Spring Boot": (r"spring", r"springframework"),
    "SQL databases": (r"\bsql\b|postgres\w*|mysql|sqlite|relational|\brdbms\b", r"psycopg|sqlite3|mysql|postgres|sqlalchemy|\bselect\b.+\bfrom\b|create table|jdbc|prisma"),
    "MongoDB": (r"mongo\w*|nosql", r"mongoose|pymongo|mongodb"),
    "Redis": (r"redis", r"\bredis\b"), "Caching": (r"cach(e|ing)", r"\bcache|ttl|lru_cache|setex|memoiz"),
    "Kafka or queues": (r"kafka|rabbitmq|message queue|\bqueues?\b|celery|event.driven", r"kafka|rabbitmq|pika|celery|bullmq|queue"),
    "REST APIs": (r"rest(ful)?\b|\bapis?\b|backend services?|web services?", r"@app\.(get|post|put|delete|route)|@router\.|app\.(get|post|put|delete)\(|router\.(get|post)|@(get|post|put|delete|request)mapping|http\.handlefunc|createserver\(|createcontext\(|basehttprequesthandler|def do_(get|post)"),
    "GraphQL": (r"graphql", r"graphql"), "gRPC": (r"grpc", r"grpc|\.proto"),
    "WebSockets": (r"web ?sockets?|real.?time", r"websocket|socket\.io|\bws\b"),
    "Docker": (r"docker|container", r"^from \S+|docker"), "Kubernetes": (r"kubernetes|k8s", r"apiversion:|kubectl"),
    "Cloud": (r"\baws\b|\bgcp\b|azure|cloud", r"boto3|aws-sdk|google\.cloud|azure"),
    "CI/CD": (r"ci/?cd|github actions|jenkins|continuous integration", r"runs-on:|jenkinsfile|pipeline \{"),
    "Testing": (r"\b(unit |automated |integration )?test(s|ing)?\b", r"\bpytest\b|unittest|def test_|node:test|\bassert\w*\(|\bCHECK\(|\bdescribe\(|\bit\(|@test\b|func test"),
    "Concurrency": (r"concurren\w*|multi.?thread\w*|parallel\w*|async\w*", r"threading|asyncio|\block\b|mutex|goroutine|go func|synchronized|executor|promise\.all|\bawait\b"),
    "Authentication": (r"auth(entication|orization)?\b|jwt|oauth|security", r"jwt|oauth|bcrypt|passport|argon2|hmac"),
    "Machine learning": (r"machine learning|\bml\b|scikit|sklearn|predictive|data science", r"sklearn|xgboost|lightgbm|train_test_split"),
    "Deep learning": (r"deep learning|neural|pytorch|tensorflow|keras|computer vision", r"\btorch\b|tensorflow|keras"),
    "NLP or LLMs": (r"\bnlp\b|\bllms?\b|natural language|transformers|\brag\b|generative ai", r"transformers|langchain|openai|spacy|nltk|llama"),
    "Data analysis": (r"pandas|numpy|data analysis|analytics", r"\bpandas\b|\bnumpy\b"),
    "Data structures and algorithms": (r"data structures?|algorithms?|problem.solving", r"tombstone|hash_?table|linked.?list|heapq|deque|bisect|priorityqueue|binary.?search|\bheap\b|\btrie\b|\bdfs\b|\bbfs\b|sliding_?window"),
    "System design": (r"system design|scalab\w*|distributed|microservices?|high.availability", r"shard|replica|load.?balanc|consistent.?hash|circuit.?breaker|rate.?limit"),
    "HTML and CSS": (r"\bhtml|\bcss\b|responsive", r"<html|display:\s*(flex|grid)|@media|<!doctype"),
    "Object-oriented design": (r"object.oriented|\boop\b", r"^\s*(public |abstract |final |export )*(class|interface) \w+"),
    "File storage": (r"file (formats?|storage)|storing data|storage format|write.ahead|append.only|persist\w*", r"fsync|os\.replace|writefile|fopen|open\([^)]*['\"][wa]b?['\"]|\.write\("),
    "Data files (CSV, JSON)": (r"\bcsv\b|data files", r"\bcsv\b|json\.(loads?|dumps?|parse|stringify)"),
    "Git": (r"\bgit\b|version control", None), "Linux": (r"linux|shell script\w*|bash", r"#!/bin/(ba)?sh|unistd\.h|\bfsync\(|sys/\w+\.h"),
}
EXT = {"Python": (".py", ".ipynb"), "JavaScript": (".js", ".jsx", ".mjs"), "TypeScript": (".ts", ".tsx"), "Java": (".java",),
       "Go": (".go",), "C++": (".cpp", ".cc", ".hpp"), "Rust": (".rs",)}
MENTION = {k: re.compile(m, re.I) for k, (m, _) in SKILLS.items()}
PROOF = {k: re.compile(p, re.I) for k, (_, p) in SKILLS.items() if p}


_PLANNED = re.compile(r"\[ \]|\bnot (yet|implemented|started|supported|used)\b|\bno\b|\btodo\b|\bplan(ned)?\b|want to add|\bwithout\b|\bfuture\b|\blater\b", re.I)


def admitted_missing(repo, skill):
    """A README line where the author says this skill is missing or only planned. Repository text can count
    against its own author, but never in their favour."""
    for f, text in repo.files.items():
        if f.lower().endswith(".md"):
            for i, line in enumerate(text.split("\n"), 1):
                if MENTION[skill].search(line) and _PLANNED.search(line):
                    return code_evidence(repo.name, f, i, i)
    return None


def mentioned(text):
    return [k for k, p in MENTION.items() if p.search(text)]


def find_proof(repo, skill):
    """Evidence for the first real line that shows the skill, or None. READMEs and comments do not count."""
    if skill == "Git":
        return commit_evidence(repo.name, repo.commits[0].sha) if repo.commits else None
    if skill in EXT:
        for f, text in repo.files.items():
            if f.endswith(EXT[skill]) and text.strip():
                line = next(i for i, l in enumerate(text.split("\n"), 1) if l.strip())
                return code_evidence(repo.name, f, line, line)
        return None
    pat = PROOF[skill]
    for f, text in repo.files.items():
        if f.lower().endswith((".md", ".txt")) and not f.lower().endswith("requirements.txt"):
            continue
        if skill == "Docker" and not re.search(r"dockerfile|compose", f, re.I):
            continue
        for i, line in enumerate(text.split("\n"), 1):
            if line.lstrip().startswith(("#", "//", "*", "/*")) and not line.startswith("#!"):
                continue
            if pat.search(line):
                return code_evidence(repo.name, f, i, i)
    return None
