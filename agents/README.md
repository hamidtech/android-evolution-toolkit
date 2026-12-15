# Local roles

Run `aet plan-run examples/plan.json` after registering the example project ID. The runner accepts only local inspection, audit and device-coverage roles. Jobs declare project IDs and dependency IDs. A dependency failure skips dependent jobs while independent jobs can continue. The runner persists a receipt after each job. The start window prevents launching more jobs after its deadline. It does not cancel a job already in progress.

External provider review is a separate, explicitly granted CLI operation. No role inherits a GitHub, device execution or provider grant.
