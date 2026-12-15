"""Project-specific review planning, not legal advice or a second release gate."""
import hashlib
import omega_evidence as evidence

PLATFORMS=("web","windows","linux","steamdeck","ios","android")
CHANNELS=("github-pages","direct-download","steam","app-store","google-play")
FEATURES=("accounts","personal_data","analytics","advertising","purchases","online_services","user_content","children_audience")
BASE=(
    ("rights","Review source and distributed asset rights, attribution and notices"),
    ("security","Review dependency vulnerabilities and release integrity"),
    ("accessibility","Review readable UI, controls, audio alternatives and accessibility needs"),
    ("distribution","Review distribution channel policies, disclosures and release requirements"),
    ("content","Review content descriptions and age-rating requirements"),
    ("privacy","Review actual data flows and disclosures, even if no collection is intended"),
)
RULES={
    "accounts":("account_lifecycle","Review authentication, account deletion and recovery"),
    "personal_data":("data_governance","Review purpose, minimization, retention, privacy notices and applicable obligations"),
    "analytics":("analytics_review","Review diagnostic collection, opt-in where required and retention"),
    "advertising":("ads_review","Review ad disclosures, provider terms, privacy and audience restrictions"),
    "purchases":("purchase_review","Review pricing, payment flow, refunds, entitlement and restoration"),
    "online_services":("online_review","Review service security, availability, moderation where relevant and data flows"),
    "user_content":("ugc_review","Review reporting, moderation, rights and abuse handling"),
    "children_audience":("audience_review","Review age-appropriate design, child privacy and distribution restrictions"),
}
def require(ok,message):
    if not ok:raise ValueError(message)

def validate(profile):
    require(isinstance(profile,dict) and set(profile)=={"schema","platforms","channels","distribution","features"}
            and type(profile["schema"]) is int and profile["schema"]==1,"Perfil de cumplimiento inválido")
    for field,choices in (("platforms",PLATFORMS),("channels",CHANNELS)):
        values=profile[field]
        require(isinstance(values,list) and 1<=len(values)<=len(choices)
                and all(isinstance(v,str) and v in choices for v in values)
                and len(set(values))==len(values),"Selección inválida: "+field)
    require(isinstance(profile["distribution"],str) and profile["distribution"] in {"free","paid","unknown"},"Distribución inválida")
    f=profile["features"]
    require(isinstance(f,dict) and set(f)==set(FEATURES)
            and all(isinstance(v,str) and v in {"yes","no","unknown"} for v in f.values()),"Características incompletas o inválidas")
    return {"schema":1,"platforms":sorted(profile["platforms"]),"channels":sorted(profile["channels"]),
            "distribution":profile["distribution"],"features":{k:f[k] for k in FEATURES}}

def plan(profile):
    p=validate(profile)
    checks=[{"id":key,"task":task,"status":"PENDIENTE","applicability":"BASELINE_REVIEW"} for key,task in BASE]
    unresolved=[]
    for feature,(key,task) in RULES.items():
        value=p["features"][feature]
        if value=="unknown":unresolved.append(feature)
        checks.append({"id":key,"task":task,"status":"PENDIENTE",
                       "applicability":{"yes":"REVIEW_REQUIRED","unknown":"SCOPE_UNKNOWN","no":"EXCLUSION_PROPOSED"}[value],
                       "declared_feature":value})
    for target in p["platforms"]:
        checks.append({"id":"platform_"+target,"task":"Review actual platform requirements and physical compatibility: "+target,
                       "status":"PENDIENTE","applicability":"REVIEW_REQUIRED"})
    for channel in p["channels"]:
        checks.append({"id":"channel_"+channel,"task":"Review current official distribution requirements: "+channel,
                       "status":"PENDIENTE","applicability":"REVIEW_REQUIRED"})
    if p["distribution"]=="unknown":unresolved.append("distribution")
    checks.append({"id":"commercial_terms","task":"Review price, consumer disclosures and distribution terms as applicable",
                   "status":"PENDIENTE","applicability":"SCOPE_UNKNOWN" if p["distribution"]=="unknown" else "REVIEW_REQUIRED"})
    return {"schema":1,"profile":p,"profile_sha256":hashlib.sha256(evidence.canonical(p)).hexdigest(),
            "status":"SCOPE_UNRESOLVED" if unresolved else "REVIEW_PENDING",
            "unknown_features":unresolved,"checks":checks,"publish_authorized":False,"gold_certified":False,
            "limitations":["Planning checklist only; no legal or platform-policy certification.",
                           "Declared absence of a feature proposes an exclusion; it does not approve NO APLICABLE.",
                           "Current official requirements and applicable jurisdictions must be reviewed independently.",
                           "Does not enable monetization, ads, analytics or network access."]}
