"""Fixed fault schedules for authorized, disposable Playtest browser contexts."""
import qa_scenarios

def validate(plan,faults):
    plan=qa_scenarios.validate(plan)
    if not isinstance(faults,list) or len(faults) not in (1,2):
        raise ValueError("Calendario de fallos inválido")
    events=[]
    for item in faults:
        if not isinstance(item,dict) or set(item)!={"before_step","action"}:
            raise ValueError("Evento de fallo inválido")
        n=item["before_step"];act=item["action"]
        if type(n) is not int or not 2<=n<=len(plan["steps"]) or not isinstance(act,str) or act not in ("offline","online","reload"):
            raise ValueError("Evento de fallo fuera de rango")
        events.append({"before_step":n,"action":act})
    def assertion(lo,hi):
        return any(s["action"] in qa_scenarios.ASSERTIONS for s in plan["steps"][lo-1:hi-1])
    first=events[0]["before_step"]
    if not assertion(1,first):raise ValueError("Falta aserción inicial")
    actions=[e["action"] for e in events]
    if actions==["offline","online"]:
        second=events[1]["before_step"]
        if second<=first or not assertion(first,second) or not assertion(second,len(plan["steps"])+1):
            raise ValueError("Se requieren aserciones durante desconexión y tras recuperación")
    elif actions==["reload"]:
        if not assertion(first,len(plan["steps"])+1):raise ValueError("Falta aserción tras recarga")
    else:raise ValueError("Solo se admite ciclo offline/online o recarga")
    return events

def hook(ctx,page,events,observations):
    def before_step(step):
        for event in events:
            if event["before_step"]!=step:continue
            observation={**event,"status":"FAIL"}
            observations.append(observation)
            action=event["action"]
            if action=="reload":
                response=page.reload(wait_until="load",timeout=20000)
                if response is None or not response.ok:raise RuntimeError("Recarga sin respuesta HTTP correcta")
                observation["http_status"]=response.status
            else:
                ctx.set_offline(action=="offline")
                online=page.evaluate("navigator.onLine")
                if online is not (action=="online"):raise RuntimeError("Estado de conexión no observado")
                observation["navigator_online"]=online
            observation["status"]="PASS"
    return before_step
