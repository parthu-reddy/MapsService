# Individual requirement and implementation folders

Every stable requirement ID has exactly two folders.

- Requirement contains the detailed outcome, prerequisites, ordered flow,
  flow diagram, preserved contract constraints and acceptance examples.
- Implementation contains source reuse, ordered coding steps, SOLID/pattern
  choices, relevant practices/lessons and actual verification/evidence needs.

The [full integration plan](../00-IMPLEMENTATION-PLAN.md) supplies the shared
architecture and delivery order. The
[engineering/security baseline](../12-ENGINEERING-AND-SECURITY-BASELINE.md)
explains the common design rules and cited industry guidance.

| ID | Requirement | Detailed need | Code-based implementation |
| --- | --- | --- | --- |
| ID-01 | Stable actor identity | [Requirement](ID-01/Requirement/README.md) | [Implementation](ID-01/Implementation/README.md) |
| ID-02 | One versioned validation contract | [Requirement](ID-02/Requirement/README.md) | [Implementation](ID-02/Implementation/README.md) |
| ID-03 | Proposed current-validation endpoint | [Requirement](ID-03/Requirement/README.md) | [Implementation](ID-03/Implementation/README.md) |
| ID-04 | Cryptographic and time rules | [Requirement](ID-04/Requirement/README.md) | [Implementation](ID-04/Implementation/README.md) |
| ID-05 | Authenticate internal boundaries | [Requirement](ID-05/Requirement/README.md) | [Implementation](ID-05/Implementation/README.md) |
| ID-06 | Results and failures | [Requirement](ID-06/Requirement/README.md) | [Implementation](ID-06/Implementation/README.md) |
| BR-01 | Adapter owner and namespace | [Requirement](BR-01/Requirement/README.md) | [Implementation](BR-01/Implementation/README.md) |
| BR-02 | Existing browser session projection | [Requirement](BR-02/Requirement/README.md) | [Implementation](BR-02/Implementation/README.md) |
| BR-03 | Sign-in and credential storage | [Requirement](BR-03/Requirement/README.md) | [Implementation](BR-03/Implementation/README.md) |
| BR-04 | CSRF and origin | [Requirement](BR-04/Requirement/README.md) | [Implementation](BR-04/Implementation/README.md) |
| BR-05 | Current lifecycle | [Requirement](BR-05/Requirement/README.md) | [Implementation](BR-05/Implementation/README.md) |
| BR-06 | Freshness and rendered data | [Requirement](BR-06/Requirement/README.md) | [Implementation](BR-06/Implementation/README.md) |
| BR-07 | Privileged sessions | [Requirement](BR-07/Requirement/README.md) | [Implementation](BR-07/Implementation/README.md) |
| GW-01 | Route matrix | [Requirement](GW-01/Requirement/README.md) | [Implementation](GW-01/Implementation/README.md) |
| GW-02 | Header sanitation and alternate paths | [Requirement](GW-02/Requirement/README.md) | [Implementation](GW-02/Implementation/README.md) |
| GW-03 | Public assets and metadata transport | [Requirement](GW-03/Requirement/README.md) | [Implementation](GW-03/Implementation/README.md) |
| GW-04 | Public origin and forwarded context | [Requirement](GW-04/Requirement/README.md) | [Implementation](GW-04/Implementation/README.md) |
| GW-05 | Budgets and retries | [Requirement](GW-05/Requirement/README.md) | [Implementation](GW-05/Implementation/README.md) |
| PM-01 | Authentication and Maps authorization | [Requirement](PM-01/Requirement/README.md) | [Implementation](PM-01/Implementation/README.md) |
| PM-02 | Privileged authentication and approval | [Requirement](PM-02/Requirement/README.md) | [Implementation](PM-02/Implementation/README.md) |
| MC-01 | Independent and machine clients | [Requirement](MC-01/Requirement/README.md) | [Implementation](MC-01/Implementation/README.md) |
| MC-02 | Quota and identity propagation | [Requirement](MC-02/Requirement/README.md) | [Implementation](MC-02/Implementation/README.md) |
| PM-03 | Audit consistency | [Requirement](PM-03/Requirement/README.md) | [Implementation](PM-03/Implementation/README.md) |
| FL-01 | Current checks during dependency failure | [Requirement](FL-01/Requirement/README.md) | [Implementation](FL-01/Implementation/README.md) |
| FL-02 | Rotation and replicas | [Requirement](FL-02/Requirement/README.md) | [Implementation](FL-02/Implementation/README.md) |
| RC-01 | Data recovery and security recovery | [Requirement](RC-01/Requirement/README.md) | [Implementation](RC-01/Implementation/README.md) |
| RC-02 | Identity evidence needed | [Requirement](RC-02/Requirement/README.md) | [Implementation](RC-02/Implementation/README.md) |
| RC-03 | Unknown history | [Requirement](RC-03/Requirement/README.md) | [Implementation](RC-03/Implementation/README.md) |
| RC-04 | Timing and forensic evidence | [Requirement](RC-04/Requirement/README.md) | [Implementation](RC-04/Implementation/README.md) |
| EV-01 | Reuse existing tests and add distinct missing checks | [Requirement](EV-01/Requirement/README.md) | [Implementation](EV-01/Implementation/README.md) |
| EV-02 | Isolated runtime | [Requirement](EV-02/Requirement/README.md) | [Implementation](EV-02/Implementation/README.md) |
| EV-03 | Evidence package | [Requirement](EV-03/Requirement/README.md) | [Implementation](EV-03/Implementation/README.md) |
| EV-04 | Logs and privacy | [Requirement](EV-04/Requirement/README.md) | [Implementation](EV-04/Implementation/README.md) |
| EV-05 | Supply chain and architecture | [Requirement](EV-05/Requirement/README.md) | [Implementation](EV-05/Implementation/README.md) |

The [response template](../09-JAVA-AGENT-RESPONSE.md) records the other agent's
capabilities and constraints for every ID. Requirements remain pending actual
Java capability and integration evidence.
