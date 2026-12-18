from operations_guardrails import MockOperationsAgent
def test_read_only_tool_is_simulated_and_audited():
    a=MockOperationsAgent(); r=a.execute("get_site_status","engineer")
    assert r["executed"] is True and r["result"]["status"]=="SIMULATED" and len(a.audit)==1
def test_network_change_is_never_executed():
    a=MockOperationsAgent(); denied=a.execute("restart_cell","engineer")
    approved=a.execute("restart_cell","admin",approved=True)
    assert denied["allowed"] is False and approved["allowed"] is True
    assert approved["executed"] is False and approved["result"]["status"]=="APPROVED_BUT_NOT_EXECUTED"
def test_unknown_action_denied():
    assert MockOperationsAgent().execute("run_arbitrary_shell","admin")["allowed"] is False
