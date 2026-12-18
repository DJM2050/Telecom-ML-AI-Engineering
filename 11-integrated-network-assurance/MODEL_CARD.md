# Model / Decision-System Card: Integrated Network Assurance

## Identity
- Name: Integrated Network Assurance baseline
- Type: Deterministic, rule-based multi-domain prioritization
- Version: 0.1
- Intended use: Demonstrate joining synthetic network and site indicators into an explainable engineering work queue.

## Inputs
Daily site-level RAN availability/accessibility/retainability/resource utilization, transport latency and packet loss, energy consumption, critical alarm counts, and open ticket counts.

## Output
One aggregated row per site with four domain component scores, a composite priority score from 0 to 100, a priority band, and a suggested human review action.

## Method
Per-domain indicators are normalized with documented clipping and linear transforms. Composite weights are RAN 0.40, transport 0.25, operations 0.25, and energy 0.10. The score is a screening heuristic; it is not a probability of failure or service impact.

## Validation
Unit tests check reproducibility, schema rejection, range validation, score bounds, ranking order, summary metadata, and empty input handling. Passing tests validates code behavior only.

## Risks and limitations
Synthetic distributions are simplified and may not represent any network. Weights, thresholds, sampling windows, counter semantics, and site-level aggregation require operator governance. Scores may obscure local context and should not be used as an automatic dispatch or configuration trigger.

## Human oversight
A qualified regional or domain engineer reviews high-priority sites, checks source evidence, and decides whether to investigate or escalate. No automated network action is implemented.

## Prohibited claims
Do not describe this prototype as deployed, carrier-grade, predictive, calibrated, or proven to reduce outages or energy costs.
