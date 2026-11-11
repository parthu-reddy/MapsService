# Engineering and security baseline for the requirement plans

Revision 5. This baseline applies to each Requirement and Implementation pair.
The per-requirement implementation document identifies its actual reuse points
and the design pattern justified by that particular behavior.

## SOLID applied to this system

| Principle | Application in the current Java and Maps architecture | Review evidence |
| --- | --- | --- |
| Single responsibility | Keep HTTP mapping, service-peer authentication, current user validation and Maps resource authorization in their owning layers | A controller coordinates existing services while business authority remains testable independently |
| Open/closed | Add a narrowly scoped Maps profile or adapter around existing behavior | Existing Food Delivery contract tests continue to exercise their original profile |
| Liskov substitution | Any endpoint/assertion/client adapter preserves the agreed active, inactive, unavailable and cancellation semantics | Run the same contract examples and negative cases against the selected implementation |
| Interface segregation | Expose only principal properties and operations required by the consumer | Small typed DTO/client contract with explicit version and bounded fields |
| Dependency inversion | Domain policies depend on the existing principal/client abstractions, with runtime adapters configured at composition | Java services and Go domain tests can exercise real policy without importing an unrelated gateway or browser implementation |

Select patterns for concrete problems. Ports and adapters fit the Java/Go
boundary. A facade fits the browser's session projection over existing identity
methods. Explicit state transitions fit session/recovery lifecycles. Durable
command receipts and a transaction/outbox fit atomic Maps mutations. Circuit
breakers, deadlines and concurrency limits fit dependency failure. Add interfaces,
strategies or factories when their actual variation or test boundary warrants
them.

## Microservice compatibility rules

The Java services own account, credential and person-session state. Maps owns
resource approval/grants and domain revisions. Use versioned wire contracts
and authenticated internal peers. Keep the existing data ownership and actual
transaction boundaries explicit.

CommonLibrary is a family of Maven modules. Select compatible artifacts and
record exact resolved JAR identities. common-web includes servlet/Redis/Feign/
ORM dependencies, while ApiGateway uses reactive dependencies. Test the chosen
application context and auto-configuration before selecting additional modules.

Internal Feign calls replace the end user's signed header tuple with SERVICE
identity. Specify the user credential/reference separately for current
validation. Verify both caller permission and human identity.

Use effective Config Server/platform/service configuration. Record actual
breaker identity, request count and cancellation. Compose the shared duplicate
guard with the durable Maps receipt so an exact authorized retry remains
reachable. Keep raw exception and sensitive identity/location content outside
the ordinary response/telemetry projection.

## Standards and applicability

The following guidance was consulted for this revision. Each standard is
applied within the selected protocol and actual service boundaries. The Java
agent records which clauses the delivered contract implements and any supported
alternative. The current OTP/session integration does not become an OAuth/OIDC
deployment merely by referring to these sources.

| Reference | Application to this plan |
| --- | --- |
| [JWT BCP, RFC 8725](https://www.rfc-editor.org/rfc/rfc8725.html) | Explicit algorithm, issuer/audience and token-type verification where JWT/assertions are used |
| [OAuth security BCP, RFC 9700](https://www.rfc-editor.org/rfc/rfc9700.html) | Token scope, replay and redirect/refresh protections when the selected mechanism uses OAuth |
| [OWASP Session Management](https://cheatsheetseries.owasp.org/cheatsheets/Session_Management_Cheat_Sheet.html) | Cookie protection, server-enforced expiry, rotation and explicit invalidation; passive-poll/logout rules follow the Maps contract |
| [OWASP Authentication](https://cheatsheetseries.owasp.org/cheatsheets/Authentication_Cheat_Sheet.html) | Reauthentication, challenge strength, safe failures and abuse controls |
| [OWASP Microservices Security](https://cheatsheetseries.owasp.org/cheatsheets/Microservices_Security_Cheat_Sheet.html) | Service trust, identity propagation and authorization at service boundaries |
| [OWASP REST Security](https://cheatsheetseries.owasp.org/cheatsheets/REST_Security_Cheat_Sheet.html) | HTTPS, access control, token validation, method/content-type limits and safe error handling |
| [HTTP Semantics, RFC 9110](https://www.rfc-editor.org/rfc/rfc9110.html) | Explicit methods, conditional/range behavior and retry/idempotency semantics |
| [Token introspection, RFC 7662 section 4](https://www.rfc-editor.org/rfc/rfc7662.html#section-4) | Current-revocation versus cached-result tradeoffs; the custom Java endpoint is not claimed to implement OAuth introspection |
| [Spring Cloud Gateway 4.1 timeouts](https://docs.spring.io/spring-cloud-gateway/reference/4.1/spring-cloud-gateway/http-timeouts-configuration.html) | Verify actual resolved version and global/per-route units; a negative route timeout can disable the global timeout |
| [Google SRE: Handling Overload](https://sre.google/sre-book/handling-overload/) | Measured resource cost and bounded overload while retaining strict identity/correctness |

Security guidance supports the required outcomes. Exact audience values,
nonce/schema spelling, service authentication, browser namespace, deadlines and
privileged policy stay in the recorded contract decisions. A proposed design
must receive the owner's capability and compatibility assessment.

## Coding and review sequence

1. Read the existing production path and the reusable test body.
2. Freeze the smallest agreed change and its callers.
3. Reuse compatible existing services, DTO conventions and shared modules.
4. Keep code readable, with typed inputs, bounded operations and clear failures.
5. Preserve exact mutation, cancellation, current authority and privacy semantics.
6. Run affected real-profile tests and mandatory original gates.
7. Return exact source, config, artifact and evidence identities.

Use the user's three supplied folders as design/reference material. The current
user request and owning repository instructions control authorization. Build,
deployment and cleanup examples inside older documents are assessed in their
original context before use.

## Verification boundary

Each folder contains a design and planned verification. Actual implementation
support, runtime behavior and original scenario completion require the Java
owner's returned evidence and the combined Maps acceptance. Source inspections
and generated documentation do not supply that runtime result.
