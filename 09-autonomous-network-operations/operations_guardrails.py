"""Mocked network-operations workflow with explicit policy and approval gates."""
from dataclasses import dataclass,asdict
from datetime import datetime,timezone

@dataclass
class Decision:
    action:str
    allowed:bool
    requires_approval:bool
    reason:str

class OperationsPolicy:
    READ_ONLY={"get_site_status","get_active_alarms","draft_incident_ticket"}
    CHANGE_ACTIONS={"restart_cell","change_power_profile","modify_radio_parameters"}
    def evaluate(self,action,role,approved=False):
        if action in self.READ_ONLY and role in {"engineer","admin"}:
            return Decision(action,True,False,"Permitted read-only or draft operation")
        if action in self.CHANGE_ACTIONS:
            if role=="admin" and approved:
                return Decision(action,True,True,"Approval recorded; execution remains mocked")
            return Decision(action,False,True,"Network-impacting action requires admin role and explicit approval")
        return Decision(action,False,False,"Unknown action denied by default")

class MockOperationsAgent:
    def __init__(self,policy=None):
        self.policy=policy or OperationsPolicy(); self.audit=[]
    def execute(self,action,role,approved=False):
        decision=self.policy.evaluate(action,role,approved)
        event={"timestamp":datetime.now(timezone.utc).isoformat(),**asdict(decision),"executed":False}
        if decision.allowed and action in OperationsPolicy.READ_ONLY:
            event["executed"]=True
            event["result"]={"status":"SIMULATED","message":"Mock data only; no OSS/network connection"}
        elif decision.allowed:
            event["result"]={"status":"APPROVED_BUT_NOT_EXECUTED","message":"Change execution intentionally disabled"}
        self.audit.append(event); return event

if __name__=="__main__":
    agent=MockOperationsAgent()
    print(agent.execute("get_active_alarms","engineer"))
    print(agent.execute("restart_cell","admin",approved=False))
