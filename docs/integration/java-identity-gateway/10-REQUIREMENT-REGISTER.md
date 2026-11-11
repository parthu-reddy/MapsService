# Requirement and implementation register

Revision 5. Every stable ID has the two detailed folders requested by the user.
Use the Requirement document for expected behavior and the Implementation
document for code reuse, coding sequence, SOLID/pattern choices and verification.

| ID | Requirement folder | Implementation folder | Delivery batches | Earlier handoff | Java status |
| --- | --- | --- | --- | --- | --- |
| ID-01 | [Stable actor identity](requirements/ID-01/Requirement/README.md) | [Implementation](requirements/ID-01/Implementation/README.md) | J0, J1, J2, M1 | JAVA-MAPS-01 / JAVA-MAPS-02 | Pending |
| ID-02 | [One versioned validation contract](requirements/ID-02/Requirement/README.md) | [Implementation](requirements/ID-02/Implementation/README.md) | J0, J1, J2, M1 | JAVA-MAPS-01 / JAVA-MAPS-02 | Pending |
| ID-03 | [Proposed current-validation endpoint](requirements/ID-03/Requirement/README.md) | [Implementation](requirements/ID-03/Implementation/README.md) | J0, J1, J2, M1 | JAVA-MAPS-01 / JAVA-MAPS-02 | Pending |
| ID-04 | [Cryptographic and time rules](requirements/ID-04/Requirement/README.md) | [Implementation](requirements/ID-04/Implementation/README.md) | J0, J1, J2, M1 | JAVA-MAPS-01 / JAVA-MAPS-02 | Pending |
| ID-05 | [Authenticate internal boundaries](requirements/ID-05/Requirement/README.md) | [Implementation](requirements/ID-05/Implementation/README.md) | J0, J1, J2, M1 | JAVA-MAPS-01 / JAVA-MAPS-02 | Pending |
| ID-06 | [Results and failures](requirements/ID-06/Requirement/README.md) | [Implementation](requirements/ID-06/Implementation/README.md) | J0, J1, J2, M1 | JAVA-MAPS-01 / JAVA-MAPS-02 | Pending |
| BR-01 | [Adapter owner and namespace](requirements/BR-01/Requirement/README.md) | [Implementation](requirements/BR-01/Implementation/README.md) | J1, J2, J3 | JAVA-MAPS-03 / JAVA-MAPS-04 / JAVA-MAPS-05 | Pending |
| BR-02 | [Existing browser session projection](requirements/BR-02/Requirement/README.md) | [Implementation](requirements/BR-02/Implementation/README.md) | J1, J2, J3 | JAVA-MAPS-03 / JAVA-MAPS-04 / JAVA-MAPS-05 | Pending |
| BR-03 | [Sign-in and credential storage](requirements/BR-03/Requirement/README.md) | [Implementation](requirements/BR-03/Implementation/README.md) | J1, J2, J3 | JAVA-MAPS-03 / JAVA-MAPS-04 / JAVA-MAPS-05 | Pending |
| BR-04 | [CSRF and origin](requirements/BR-04/Requirement/README.md) | [Implementation](requirements/BR-04/Implementation/README.md) | J1, J2, J3 | JAVA-MAPS-03 / JAVA-MAPS-04 / JAVA-MAPS-05 | Pending |
| BR-05 | [Current lifecycle](requirements/BR-05/Requirement/README.md) | [Implementation](requirements/BR-05/Implementation/README.md) | J1, J2, J3 | JAVA-MAPS-03 / JAVA-MAPS-04 / JAVA-MAPS-05 | Pending |
| BR-06 | [Freshness and rendered data](requirements/BR-06/Requirement/README.md) | [Implementation](requirements/BR-06/Implementation/README.md) | J1, J2, J3 | JAVA-MAPS-03 / JAVA-MAPS-04 / JAVA-MAPS-05 | Pending |
| BR-07 | [Privileged sessions](requirements/BR-07/Requirement/README.md) | [Implementation](requirements/BR-07/Implementation/README.md) | J1, J4 | JAVA-MAPS-03 / JAVA-MAPS-04 / JAVA-MAPS-05 | Pending |
| GW-01 | [Route matrix](requirements/GW-01/Requirement/README.md) | [Implementation](requirements/GW-01/Implementation/README.md) | J1, J3 | JAVA-MAPS-02 / JAVA-MAPS-05 | Pending |
| GW-02 | [Header sanitation and alternate paths](requirements/GW-02/Requirement/README.md) | [Implementation](requirements/GW-02/Implementation/README.md) | J1, J3 | JAVA-MAPS-02 / JAVA-MAPS-05 | Pending |
| GW-03 | [Public assets and metadata transport](requirements/GW-03/Requirement/README.md) | [Implementation](requirements/GW-03/Implementation/README.md) | J1, J3 | JAVA-MAPS-02 / JAVA-MAPS-05 | Pending |
| GW-04 | [Public origin and forwarded context](requirements/GW-04/Requirement/README.md) | [Implementation](requirements/GW-04/Implementation/README.md) | J1, J3 | JAVA-MAPS-02 / JAVA-MAPS-05 | Pending |
| GW-05 | [Budgets and retries](requirements/GW-05/Requirement/README.md) | [Implementation](requirements/GW-05/Implementation/README.md) | J1, J3 | JAVA-MAPS-02 / JAVA-MAPS-05 | Pending |
| PM-01 | [Authentication and Maps authorization](requirements/PM-01/Requirement/README.md) | [Implementation](requirements/PM-01/Implementation/README.md) | M1, J3, J4 | JAVA-MAPS-03 / JAVA-MAPS-04 | Pending |
| PM-02 | [Privileged authentication and approval](requirements/PM-02/Requirement/README.md) | [Implementation](requirements/PM-02/Implementation/README.md) | J1, J4 | JAVA-MAPS-03 / JAVA-MAPS-04 | Pending |
| MC-01 | [Independent and machine clients](requirements/MC-01/Requirement/README.md) | [Implementation](requirements/MC-01/Implementation/README.md) | J1, J4 | JAVA-MAPS-01 / JAVA-MAPS-03 / JAVA-MAPS-06 | Pending |
| MC-02 | [Quota and identity propagation](requirements/MC-02/Requirement/README.md) | [Implementation](requirements/MC-02/Implementation/README.md) | J1, J3, J4 | JAVA-MAPS-01 / JAVA-MAPS-03 / JAVA-MAPS-06 | Pending |
| PM-03 | [Audit consistency](requirements/PM-03/Requirement/README.md) | [Implementation](requirements/PM-03/Implementation/README.md) | M1, J3, J4 | JAVA-MAPS-03 / JAVA-MAPS-04 | Pending |
| FL-01 | [Current checks during dependency failure](requirements/FL-01/Requirement/README.md) | [Implementation](requirements/FL-01/Implementation/README.md) | J2, J5 | JAVA-MAPS-03 / JAVA-MAPS-06 | Pending |
| FL-02 | [Rotation and replicas](requirements/FL-02/Requirement/README.md) | [Implementation](requirements/FL-02/Implementation/README.md) | J2, J5 | JAVA-MAPS-03 / JAVA-MAPS-06 | Pending |
| RC-01 | [Data recovery and security recovery](requirements/RC-01/Requirement/README.md) | [Implementation](requirements/RC-01/Implementation/README.md) | J5 | JAVA-MAPS-03 / JAVA-MAPS-06 | Pending |
| RC-02 | [Identity evidence needed](requirements/RC-02/Requirement/README.md) | [Implementation](requirements/RC-02/Implementation/README.md) | J5 | JAVA-MAPS-03 / JAVA-MAPS-06 | Pending |
| RC-03 | [Unknown history](requirements/RC-03/Requirement/README.md) | [Implementation](requirements/RC-03/Implementation/README.md) | J5 | JAVA-MAPS-03 / JAVA-MAPS-06 | Pending |
| RC-04 | [Timing and forensic evidence](requirements/RC-04/Requirement/README.md) | [Implementation](requirements/RC-04/Implementation/README.md) | J5 | JAVA-MAPS-03 / JAVA-MAPS-06 | Pending |
| EV-01 | [Reuse existing tests and add distinct missing checks](requirements/EV-01/Requirement/README.md) | [Implementation](requirements/EV-01/Implementation/README.md) | J0, J1, J2, M1, J3, J4, J5, M2 | JAVA-MAPS-06 | Pending |
| EV-02 | [Isolated runtime](requirements/EV-02/Requirement/README.md) | [Implementation](requirements/EV-02/Implementation/README.md) | J0, J1, J2, M1, J3, J4, J5, M2 | JAVA-MAPS-06 | Pending |
| EV-03 | [Evidence package](requirements/EV-03/Requirement/README.md) | [Implementation](requirements/EV-03/Implementation/README.md) | J0, J1, J2, M1, J3, J4, J5, M2 | JAVA-MAPS-06 | Pending |
| EV-04 | [Logs and privacy](requirements/EV-04/Requirement/README.md) | [Implementation](requirements/EV-04/Implementation/README.md) | J0, J1, J2, M1, J3, J4, J5, M2 | JAVA-MAPS-06 | Pending |
| EV-05 | [Supply chain and architecture](requirements/EV-05/Requirement/README.md) | [Implementation](requirements/EV-05/Implementation/README.md) | J0, J1, J2, M1, J3, J4, J5, M2 | JAVA-MAPS-06 | Pending |

## Response status meanings

| Status | Meaning |
| --- | --- |
| existing_verified | Current implementation and linked actual tests satisfy the returned scope |
| existing_unverified | Code exists and required runtime proof remains pending |
| can_implement | Owner identifies feasible implementation, tests and dependencies |
| supported_with_constraints | Exact limits, preserved outcomes and affected variants described |
| cannot_support | Technical/ownership reason and compatible alternative supplied |
| needs_decision | Exact policy/access/design decision and responsible party identified |
| not_applicable | Actual scope exclusion justified and remaining variant identified |

A capability verdict applies to an identified build, profile and test scope.
Original procedure acceptance uses the complete original assertions.
