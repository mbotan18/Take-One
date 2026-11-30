"""Question types: how to recognise each one, what a good answer contains, and what a reviewer should look for.

Each element is (name, words that suggest it was covered, prompt shown to the speaker). The word patterns only say
whether something was mentioned. Whether it was any good is the reviewer's job, using `strong` and `weak`.
"""
import re

PEOPLE = (r"\b(communicat|inform|tell (?:them|my|the|people|everyone)|update|escalat|manager|team|stakeholder|let .{1,20} know|"
          r"reassur|apolog|empath|explain|colleague)")
EXAMPLE = r"\b(for example|for instance|such as|an example|when i|i once|last year|in my|i (?:taught|had to|did this))\b"
ACTION = (r"\bi(?:'d| then| also)? ?(?:built|led|made|created|set|fixed|found|traced|took|organi[sz]ed|wrote|asked|suggested|"
          r"decided|worked|started|designed|spoke|ran|changed|developed|proposed|solved|went|put|split|agreed|tested|"
          r"investigated|researched|learned|learnt|introduced|automated|planned|presented)\b")
TRADEOFF = (r"\b(however|trade.?off|risks?\b|downside|balance|careful|challenge|although|on the other hand|at the same time|"
            r"security|privacy|depends)")

TYPES = {
    "behavioural": dict(
        label="Past experience (tell me about a time)",
        elements=[
            ("situation", r"\b(when i|while i|during|last year|in my|there was|i was|we were|at the time|for my|at university|at work)\b",
             "Where and when, in one sentence"),
            ("challenge", r"\b(challeng|difficult|problem|struggl|obstacle|issue|hard(?:est)?\b|disagree|conflict|pressure|unexpected|went wrong|fail)",
             "What made it hard"),
            ("your action", ACTION, "What you did yourself, and why that way"),
            ("result", r"\b(as a result|which meant|result(?:ed|s)?\b|in the end|led to|saved|earned|reduced|increased|improved|delivered|"
             r"achieved|won\b|it worked|finished|launched|completed|passed|outcome)", "What changed, with a number if you have one"),
            ("reflection", r"\b(learn(?:ed|t)\b|reali[sz]ed|taught me|since then|next time|looking back|takeaway|stuck with me|i now\b|lesson)",
             "What you learned or do differently")],
        strong="One real, specific story. Own contribution is clear, the choice of approach is explained, the result is concrete, the lesson is genuine.",
        weak="Generic or hypothetical, hides behind 'we', all background and little action, no result."),
    "situational": dict(
        label="Situational (what would you do)",
        elements=[
            ("understand first", r"\b(find out|understand|clarify|ask(?:ing)? (?:them|him|her|for|what|why|the|questions)|gather|listen|establish|"
             r"check (?:what|whether|if|the)|get the facts|speak (?:to|with)|talk (?:to|with)|assess)", "What you would find out before acting"),
            ("priority and impact", r"\b(priorit|impact|urgen|risk|most important|affect|consequence|deadline|severity|critical|serious|matters|when they need)", "What matters most, and to whom"),
            ("steps you would take", r"(?s)(?:\b(?:i would|i'd|i'll|i will)\b.*?){2}", "Two or three concrete steps, in order"),
            ("people", PEOPLE, "Who you would involve or keep informed"),
            ("follow-through", r"\b(follow(?:ing)? up|afterwards|check in|make sure|review|prevent|so (?:that )?it (?:doesn't|does not|won't)|"
             r"learn|next time|monitor|feedback)", "How you would know it worked")],
        strong="Asks before assuming, weighs competing interests, gives ordered realistic steps with reasons, knows when to escalate, checks the outcome. A short real example helps.",
        weak="Jumps to a fix, vague good intentions, ignores one side, never involves anyone, or describes only the ideal case."),
    "technical": dict(
        label="Technical problem",
        elements=[
            ("scope and impact", r"\b(impact|affect|how many|severity|urgen|priorit|scope|critical|which users|everyone|serious|who (?:is|are|can't|cannot))|when it started", "Who is affected and how badly"),
            ("gather evidence", r"\b(logs?\b|error messages?|reproduc|replicat|recreat|metrics|recent (?:change|deploy|update|release)|"
             r"what (?:has |had )?changed|symptoms?|diagnos|dashboards?)", "What you would look at: logs, changes, reproducing it"),
            ("isolate the cause", r"\b(isolat|narrow|rul(?:e|ing) (?:it |things |them )?out|eliminat|root cause|hypothes|one (?:thing|change|variable) at a time|"
             r"step by step|compar|component|pinpoint)", "How you would narrow it down"),
            ("fix and test", r"\b(fix|roll(?:ing|ed)? ?(?:it )?back|restor|workaround|patch|test|verify|confirm|restart|resolv)", "Workaround, fix, and proof it works"),
            ("communicate", PEOPLE, "Who you would update or escalate to"),
            ("prevent", r"\b(prevent|document|write (?:it )?up|post.?mortem|alert|monitoring|so (?:that )?it (?:doesn't|does not|won't)|"
             r"happen(?:s|ing)? again|lessons?|automated tests?|knowledge base|run ?book)", "How you would stop it recurring")],
        strong="Logical and ordered: impact, evidence, hypothesis, safe test, fix, verify, prevent. Separates restoring service from finding the cause. Technically correct and explained for a non-expert.",
        weak="Random trial and error, 'restart it' or 'ask someone' only, risky changes in production, jargon with no reasoning, wrong technical claims."),
    "learning": dict(
        label="Unfamiliar task or technology",
        elements=[
            ("understand the task", r"\b(requirement|understand|goal|what (?:it|the \w+) needs|achieve|what (?:success|good|done) looks|scope|clarif|break(?:ing)? .{1,20}(?:down|into)|outcome)", "What the task actually needs"),
            ("learn deliberately", r"\b(documentation|docs\b|tutorial|course|read|official|research|guide|basics|fundamentals)", "Where you would learn it from"),
            ("build on what you know", r"\b(similar|already know|concepts?|transfer|compar|experience (?:with|in)|previous|same principles?|reminds)", "What carries over from things you know"),
            ("small steps and testing", r"\b(small|tiny|quick version|prototype|proof of concept|simple version|start with|experiment|test|iterat|minimum|sandbox)", "A first small version you can check"),
            ("ask for help", r"\b(ask\b|asking|colleague|senior|mentor|team|code review|feedback|pair|someone who|expert)", "When you would ask, and whom"),
            ("real example", EXAMPLE, "A time you did this")],
        strong="Realistic plan with a deadline in mind, learns just enough to build something small, reuses known concepts, asks early and specifically, checks quality. Backs it with a real example.",
        weak="'I'm a fast learner' with no method, learns everything before starting, never asks for help, or hides not knowing."),
    "integrity": dict(
        label="Risk, error or ethics",
        elements=[
            ("act promptly", r"\b(immediate|straight ?away|right away|as soon as|promptly|quickly|at once|first thing|without delay)", "Speed: what happens first"),
            ("escalate", r"\b(escalat|report|manager|security team|supervisor|raise|complian|incident|notify|data protection)", "Who you would tell"),
            ("contain safely", r"\b(contain|isolat|limit|restrict|disabl|secur(?:e|ing)\b|avoid|minimi[sz]|need.to.know|confidential|"
             r"(?:not|n't|without) (?:\w+ )?(?:touch|shar|copy|access|try|hid|ignor|open)|spread|paus|stop(?:s|ping)? (?:it|the))", "How you would stop it getting worse, within your authority"),
            ("record the facts", r"\b(document|record|evidence|notes?\b|write (?:it )?down|screenshot|what i (?:saw|found)|timeline|facts)", "What you would write down"),
            ("who is affected", r"\b(customers?|clients?|users?|affected|impact|trust|regulat|harm)", "Who could be harmed"),
            ("honesty and prevention", r"\b(honest|transparen|own up|responsib|root cause|prevent|learn|follow(?:ing)? up|review|happen again|my (?:own )?mistake)", "Openness, then stopping a repeat")],
        strong="Reports promptly through the right channel, protects people first, stays within authority, does not explore or spread sensitive data, keeps a factual record, is honest even if it was their own mistake.",
        weak="Quietly fixes or hides it, delays to be certain, investigates sensitive data personally, tells the wrong people, or forgets those affected."),
    "insight": dict(
        label="Opinion or industry view",
        elements=[
            ("clear position", r"\b(i think|i believe|in my view|my view|i'd argue|the (?:main|biggest|most important)|for me)\b", "Your answer in one sentence"),
            ("concrete example", r"\b(for example|for instance|such as|an example|like when|take the|something like)", "A specific case, not a trend word"),
            ("customer side", r"\b(customers?|clients?|users?|people|consumers?|patients?|public)\b", "What it changes for the people served"),
            ("business side", r"\b(business|cost|revenue|profit|efficien|operat|productiv|compan|firm|competit|staff|employees)", "What it changes for the organisation"),
            ("trade-off or risk", TRADEOFF, "What could go wrong or must be balanced"),
            ("link to this organisation or you", r"\b(this (?:company|firm|role|business)|your (?:company|firm|business|customers|clients)|i've (?:seen|used|worked)|in my|when i)", "Why it matters here, or where you saw it")],
        strong="Takes a position, answers every side the question names, uses a specific and accurate example, sees a trade-off, ties it to this organisation.",
        weak="Buzzwords (AI, blockchain, digital) with no mechanism, true of any company, one-sided, unsupported claims."),
    "why_firm": dict(
        label="Why this firm",
        elements=[
            ("specific reason", r"\b(because|reason|attract|drew|drawn|interests me|appeal|stands? out|culture|mission|mainly)", "The main reason, first"),
            ("evidence of research", r"\b(i read|saw|noticed|recent|announc|spoke|talked to|report|launch|according|strategy|acqui|results)", "A true, current fact about them"),
            ("difference from rivals", r"\b(unlike|compared|competitor|rivals?|other (?:firms|companies|banks|employers|places)|rather than|whereas|differen|unique|only (?:firm|company|one))", "Why them and not a competitor"),
            ("link to your experience", r"\b(when i|i've|i have (?:worked|been|built|done)|in my|my experience|i (?:built|led|worked|learned|learnt|enjoyed|studied)|worked (?:in|at|for|on)\b|fits me)", "Why that matters to you, from something you did"),
            ("what you would contribute", r"\b(contribut|i'd bring|i would bring|offer|help (?:you|the|your)|make a difference|use my)", "What they get from you")],
        strong="Could not be said of a competitor: swap the name and it stops being true. Accurate, current facts, a reason they matter to this person, and something given back.",
        weak="Prestige, size or 'great culture' with no proof, facts from the home page only, out of date or wrong facts, all about what they gain."),
    "why_role": dict(
        label="Why this role or career",
        elements=[
            ("understands the job", r"\b(day.to.day|involves?|responsib|the (?:role|job|work|team)|working (?:on|with)|projects?|clients?|analys|rotat)", "What the job actually involves"),
            ("specific appeal", r"\b(because|reason|attract|drew|drawn|interests me|appeal|enjoy|like (?:that|the|how)|excites|mainly)", "Which part you want, and why"),
            ("evidence you suit it", r"\b(when i|i've|i have (?:worked|been|built|done)|in my|my experience|i (?:built|led|worked|learned|learnt|enjoyed|studied|ran|made|solved))", "Something you did that resembles it"),
            ("what you would contribute", r"\b(contribut|i'd bring|i would bring|offer|help (?:you|the|your)|use my|add)\b", "What you would add"),
            ("where it leads", r"\b(learn|grow|develop|future|long.?term|career|next (?:few )?years?|hope to|opportunit|become)", "A realistic direction")],
        strong="Knows what the work really is, including the unglamorous parts, has tried something like it, and has a believable direction.",
        weak="Job-advert wording, title or pay, 'a stepping stone', or reasons that fit any role."),
    "why_you": dict(
        label="Why you",
        elements=[
            ("clear claim", r"\b(i(?:'m| am) (?:good|strong|someone|a |able|the)|my (?:main|biggest|greatest|first|strength)|i(?:'d| would)? bring|what i (?:bring|offer)|two (?:things|reasons)|three (?:things|reasons))", "Two or three reasons, named at the start"),
            ("proof", EXAMPLE + "|" + ACTION, "Evidence for each, from something you did"),
            ("match to what they need", r"\b(you need|you(?:'re| are) looking for|the role (?:needs|involves|requires)|this role|the job|your team|description|which matters|matters (?:here|because))", "Tie it to what the role asks for"),
            ("what sets you apart", r"\b(combin|both|unusual|not many|most people|unlike|differen|rare|alongside|as well as)", "The mix others may not have"),
            ("value to them", r"\b(so i (?:can|could|would)|contribut|from day one|quickly|help (?:you|the|your)|means (?:i|you|that)|deliver|add)\b", "What they get, and how soon")],
        strong="Few claims, each proved, each tied to the role. Confident without running others down. Honest about level.",
        weak="Adjective lists, 'hard-working and passionate', claims with no proof, comparing themselves with people they have not met."),
    "market": dict(
        label="Company, market or news knowledge",
        elements=[
            ("the fact or event", r"\d|\b(announc|reported|recent|last (?:week|month|year|quarter)|this year|according|acqui|merg|launch|rose|fell|raised|cut)", "What is happening, with a date or figure"),
            ("why it is happening", r"\b(because|driven by|due to|caused|reason|as a result|pressure|demand|regulat|behind (?:this|it))", "The cause"),
            ("effect on this business", r"\b(customers?|clients?|margins?|costs?|revenue|profit|competit|market share|affect|impact|means (?:that|for))", "Who gains, who loses, and what it means here"),
            ("your view", r"\b(i think|i believe|in my view|i'd expect|i would expect|i'd argue|to me|my view)", "What you make of it"),
            ("uncertainty or other side", TRADEOFF + r"|\b(uncertain|might|could also|unless|not clear)", "What could prove you wrong"),
            ("source", r"\b(i read|according|financial times|\bft\b|bloomberg|reuters|bbc|economist|report|results|annual)", "Where you saw it")],
        strong="Accurate and current, explains cause and effect, says what it means for this firm and its clients, has a view and knows its limits.",
        weak="Headline with no consequence, stale or wrong figures, no view, buzzwords."),
    "self": dict(
        label="About you (strengths, weaknesses, skills)",
        elements=[
            ("direct claim", r"\b(strength|skill|weakness|i(?:'m| am) (?:good|strong|someone|a |able)|i tend|my (?:main|biggest|greatest|first))", "Name it straight away"),
            ("evidence", EXAMPLE + "|" + ACTION, "Proof from something you did"),
            ("self-awareness", r"\b(reali[sz]ed|feedback|noticed|learn|work(?:ing)? on|used to|tend to|aware)", "What you know about yourself"),
            ("relevance", r"\b(role|job|team|position|this (?:company|programme|internship|role)|would help|useful)", "Why it matters for this role"),
            ("growth", r"\b(improv|goal|now i|develop|practi[cs]|course|since then|growing|get better)", "What you are doing about it")],
        strong="Few, honest, evidenced claims that matter for the role. A weakness is real and has a working fix.",
        weak="Adjective lists, fake weaknesses, life story with no point."),
    "case": dict(
        label="Case, estimate or judgement call",
        elements=[
            ("clarify and assume", r"\b(clarif|assum|defin|understand|depends)", "Assumptions, out loud"),
            ("structure", r"\b(first|second|break|split|parts?|steps?|segments?|factors?|options?)\b", "How you would split the problem"),
            ("analysis", r"\d|\b(percent|estimat|calculat|roughly|compar|average|million|hundred|thousand)", "Numbers or comparison"),
            ("trade-offs", TRADEOFF, "What you are giving up"),
            ("recommendation", r"\b(recommend|i(?: would|'d) (?:choose|go|suggest|pick)|my answer|conclusion|overall|therefore|in short)", "A clear answer"),
            ("sense check", r"\b(sanity|sense|reasonable|validate|check|more time|next step|would change my mind)", "Does it hold up")],
        strong="Structured, explicit assumptions, sound arithmetic and logic, commits to an answer, tests it.",
        weak="No structure, unexplained numbers, no recommendation."),
    "pitch": dict(
        label="Pitch, presentation or role play",
        elements=[
            ("audience need", r"\b(you|your|imagine|problem|need|looking for)\b", "Start with what they care about"),
            ("core message", r"\b(that's why|what (?:we|i|it) (?:do|offer)|offer|solution|the key|in short|simply|idea)", "One message"),
            ("proof", r"\d|" + EXAMPLE, "Evidence or a story"),
            ("handle an objection", r"\b(you (?:might|may)|concern|worri|however|i understand|appreciate)", "Meet the obvious doubt"),
            ("next step", r"\b(next step|let's|would you|shall we|meet|try it|sign|join|thank you)", "Ask for something")],
        strong="Tailored to the listener, one clear message, proof, meets an objection, ends with an ask. In role play: listens and stays in role.",
        weak="Feature list, generic, no ask."),
    "general": dict(
        label="General",
        elements=[
            ("direct answer", r"\b(i think|i believe|yes|the main|i would|i'd|for me)\b", "Answer first"),
            ("reason", r"\b(because|reason|so that|since|which means)\b", "Why"),
            ("example", EXAMPLE, "A specific case"),
            ("close", r"\b(overall|in short|in the end|finally|that's why|which is why|to sum up)\b", "End on the point")],
        strong="Answers directly, gives reasons and one real example, ends cleanly.",
        weak="Circles the question, abstract, trails off."),
}
HYPOTHETICAL = {"situational", "technical", "learning", "integrity"}

_HYP = r"\b(imagine|suppose|scenario|what (?:would|do) you do|how (?:would|do) you|what if|if (?:you|a|an|your|the)|you (?:are|'re) (?:given|asked|told|working|in)|it is your|you (?:discover|notice|find|spot))\b"
_MARKET = (r"\bnews\b|\b(?:a|the|recent|big|latest) deal\b|competitors?\b|\btrends?\b|what do you know about|interest rates|inflation|econom|"
           r"(?:makes|sets) (?:us|our \w+) (?:different|apart)|facing (?:the|our)|risks? (?:do|does|facing|to|for) |(?:industry|sector|market)\b.*(?:going|heading|chang|look)|"
           r"affect(?:ing)? (?:our|the) (?:business|industry|firm|company|sector|clients|market)|in (?:the|our|this) (?:industry|sector|market)")
_DETECT = [  # first match wins
    ("behavioural", r"\b(?:tell|talk) (?:me|us) (?:about|through) (?:a|an|the|your|one|any)\b(?! ?(?:self|strength|weakness|skill|motivation|interest|passion|recent|news))|\btime (?:when|that|you|where|in which)\b|"
                    r"\bdescribe (?:a|an|the) (?:time|situation|project|problem|occasion|challenge|team|goal|moment)|\bexample of (?!what)|\bmost proud of|"
                    r"\bhave you ever|\bwhen have you|\b(?:you have|you've) (?:faced|worked|done|had|led|made|achieved)|walk (?:me|us) through (?:a|an|one|the) (?:time|project|situation|decision|problem)|\b(?:did|have) you (?:face|overcome|faced|worked|dealt|handle)"),
    ("self", r"about yourself|describe yourself|strength|weakness|skills (?:would|do|can) you|your (?:skills|passion|interests|hobbies|background|cv|resume)|skills will|proud|three words|keep growing"),
    ("why_you", r"why you\b(?! (?:want|chose|left|applied|think|are interested))|why should we|(?:right|good|best|great|suitable|ideal) (?:person|fit|candidate|match)|suit(?:ed|able) (?:to|for)|you (?:apart|stand out)|"
                r"(?:would|can|could|do|will) you (?:bring|offer|contribute|add)|hire you|choose you"),
    ("pitch", r"\b(?:sell|pitch|present|convince|persuade) (?:me|us|this|a|an|the)|role.?play|elevator|minute presentation"),
    ("case", r"\b(?:estimate|how many|market siz|calculate|case study|which (?:option|project|of these) would|would you (?:invest|choose|launch)\b)"),
    ("insight", r"\b(?:how|what|why) do you think|your (?:view|opinion)"),
    ("market", _MARKET),
    ("insight", r"\b(?:how|what|why) do you think|\bwhat (?:are|is) (?:the|your (?:view|opinion))|\btrends?\b|\bnews\b|in the (?:industry|sector|market)|\bfuture of|\bimpact of|facing (?:the|our)|what do you know about|\bimportance of|\bbenefits of|\bhow (?:will|might|could|is|are|has) .*\b(?:chang|affect|shap|transform|disrupt)|what does .* mean to you"),
    ("why", r"^\W*why\b|\bwhy (?:do you|are you|did you|have you|us|this|our)|attract|interest(?:s|ed)? (?:in|you)|motivat|see yourself|what do you (?:hope|want)"),
]
_INTEGRITY = r"sensitive|breach|expos|confidential|unethical|ethic|integrity|complian|dishonest|privacy|data protection|cheat|steal|against (?:the )?(?:policy|rules)|(?:discover|spot|notice|find|realise|realize|made|make) .{0,30}(?:mistake|error)"
_LEARNING = r"never (?:used|done|seen|worked)|unfamiliar|not familiar|haven't (?:used|done)|(?:don't|didn't|do not) know|new to you|no experience|for the first time"
_TECH = r"\b(systems?|application|software|outage|bug|code|database|network|server|api|debug|website|app|technical|deploy\w*|cloud|hardware|program)\b"


_ROLE = (r"\b(role|position|job|career|division|desk|team|stream|track|programme|program|internship|scheme|become|field|function|department|"
         r"five years|see yourself|motivat\w*|consulting|law|banking|engineering|technology|marketing|audit|teaching|"
         r"be an? \w+|working in|interested in (?!us|our|this (?:firm|company)))")


def detect(text):
    """Best-guess question type. A hypothetical is checked first unless the question plainly asks for a past event."""
    t = " ".join(text.lower().replace("’", "'").split())
    if re.search(_DETECT[0][1], t) and not re.match(r"^\W*(imagine|suppose)", t):
        return "behavioural"
    for kind, p in _DETECT[1:5]:
        if re.search(p, t):
            return kind
    if re.search(_HYP, t) and not re.search(r"how do you (?:think|see|view)", t):
        if re.search(_MARKET, t) and not re.search(r"\byou (?:do|handle|approach|respond|react)|would you\b", t):
            return "market"
        if re.search(_INTEGRITY, t):
            return "integrity"
        if re.search(_LEARNING, t):
            return "learning"
        return "technical" if re.search(_TECH, t) else "situational"
    if re.match(r"^\W*why\b", t) and not re.search(r"do you think", t):  # "Why us and not a competitor?" is not a market question
        return "why_role" if re.search(_ROLE, t) else "why_firm"
    for kind, p in _DETECT[5:]:
        if re.search(p, t):
            return ("why_role" if re.search(_ROLE, t) else "why_firm") if kind == "why" else kind
    return "general"


def parts(text):
    """The separate things a question asks for, so a multi-part question can be checked part by part."""
    out = []
    for s in re.split(r"(?<=[.?!])\s+", " ".join(text.split())):
        ask = s.endswith("?") or re.match(r"(?i)\W*(tell|describe|explain|give|talk|discuss|share|outline|walk)\b", s)
        if not ask:
            continue
        for p in re.split(r"(?i),?\s+(?:and\s+)?(?=why\s+(?:this|us|you|here|me|our|the)\b|why\s+(?:this|us|you|here|me|our|the)\b|(?:what|how|why|when|who|which|where)\s+(?:was|were|did|do|does|would|will|is|are|have|has|can|could|should|challenges?|steps?|lessons?)\b)", s):
            p = p.strip(" ,.?")
            if len(p.split()) >= 2:
                out.append(p[0].upper() + p[1:])
    return out or [text.strip()]


def kinds(kind, question):
    """A combined question ("why us, and why you?") is held to each type it asks for."""
    out = [kind]
    mix = ("why_firm", "why_role", "why_you", "market", "insight")
    if kind in mix:
        out += [k for k in dict.fromkeys(map(detect, parts(question))) if k in mix and k not in out]
    return out


def elements(kind, question):
    found = {}
    for k in kinds(kind, question):
        for name, pattern, prompt in TYPES[k]["elements"]:
            found.setdefault(name, (name, pattern, prompt))
    return list(found.values())


def label(kind, question):
    return " + ".join(TYPES[k]["label"] for k in kinds(kind, question))


def check(kind, text, company="", question=""):
    """Which elements were mentioned in the answer."""
    low = text.lower().replace("’", "'")
    extra = company.strip().lower()
    out = []
    for name, pattern, prompt in elements(kind, question):
        hit = bool(re.search(pattern, low))
        if extra and name in ("link to this organisation or you", "evidence of research", "effect on this business"):
            hit = hit or extra in low
        out.append({"name": name, "heard": hit, "prompt": prompt})
    return out


def outline(kind, text):
    return {"kind": kind, "label": label(kind, text), "parts": parts(text),
            "elements": [{"name": n, "prompt": p} for n, _, p in elements(kind, text)]}
