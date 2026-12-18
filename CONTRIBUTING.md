# Contributing

## Engineering standards

- Keep projects independently runnable where practical.
- Prefer small, reviewable modules over monolithic notebooks.
- Put reusable production-oriented code in `src/`; use notebooks for exploration and explanation.
- Add tests for data validation, feature logic, model interfaces, and critical workflows.
- Record the dataset source, license, schema, limitations, and split strategy.
- Pin or constrain dependencies and document supported Python versions.
- Never commit secrets, production network configurations, customer data, or confidential operator information.

## Project status

Use these definitions consistently:

- **Planned:** scope and acceptance criteria documented; implementation not yet evidenced.
- **In progress:** code is being developed; not yet fully validated.
- **Implemented:** documented functionality runs using the published instructions.
- **Validated:** automated tests and evaluation evidence are recorded.
- **Deployed:** repeatable deployment completed and operational checks documented.

Do not promote a status without evidence.

## Pull request checklist

- [ ] Scope and expected operational value are clear.
- [ ] Data provenance and privacy constraints are documented.
- [ ] Reproduction instructions are complete.
- [ ] Tests pass and evaluation metrics are reported.
- [ ] Limitations, failure modes, and model risks are documented.
- [ ] No secrets or restricted data are included.
