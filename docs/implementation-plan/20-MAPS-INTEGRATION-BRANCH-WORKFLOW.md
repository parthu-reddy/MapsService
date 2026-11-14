# Maps cross-repository integration workflow

User decision, 14 November 2026. Any agent working on a Maps procedure may
implement and test the Java, shared-library, gateway or Food Delivery UI
changes that the procedure actually needs, using the branches below. The Java
agent reviews changes through pull requests. This supersedes the older
Java-owner-only implementation rule and the instruction to wait for a general
Java handoff or the end of Maps implementation.

## Repositories and review

| Repository | Authorized integration branch | Open review PR on 14 November 2026 |
| --- | --- | --- |
| IdentityService | [`codex/maps-production-integration`](https://github.com/parthu-reddy/IdentityService/tree/codex/maps-production-integration) | [#4](https://github.com/parthu-reddy/IdentityService/pull/4) |
| FoodDeliveryCommonLibrary | [`codex/maps-production-integration`](https://github.com/parthu-reddy/FoodDeliveryCommonLibrary/tree/codex/maps-production-integration) | [#3](https://github.com/parthu-reddy/FoodDeliveryCommonLibrary/pull/3) |
| FoodDeliveryAppUI | [`codex/maps-production-integration`](https://github.com/parthu-reddy/FoodDeliveryAppUI/tree/codex/maps-production-integration) | [#6](https://github.com/parthu-reddy/FoodDeliveryAppUI/pull/6) |
| ApiGateway | [`codex/maps-production-integration`](https://github.com/parthu-reddy/ApiGateway/tree/codex/maps-production-integration) | [#3](https://github.com/parthu-reddy/ApiGateway/pull/3) |

These are collaboration branches for implementation and review. The Java agent
reviews the identity, gateway, and shared-security contracts and any affected
Food Delivery behavior. Default-branch merges in those repositories and
production deployment require their existing review and authorization. For a
dependency outside the four repositories, inspect and reuse its supported
interface and record any concrete change needed through its owner.

## Implementation and testing

1. Start with the original Maps procedure and the [current handoff](../integration/JAVA-CHANGE-REQUIREMENTS.md).
   Record the affected assertions, owning endpoint and component, actual
   dependency, current behavior, and exact branch or artifact inspected. Use the
   current branch contract if it meets the requirement. Build and test ready
   Maps-only pieces while any combined fixture is being prepared.
2. Read the repository's own agent instructions and fetch the remote integration
   branch. Use a clean checkout or isolated worktree under
   `/Users/parthureddy/Documents/MapsDependenciesClones.nosync/`. The local
   CommonLibrary checkout may be named `CommonLibrary`; verify that its remote is
   `parthu-reddy/FoodDeliveryCommonLibrary`. If the remote branch is missing and
   the repository requires changes, create `codex/maps-production-integration`
   from the current default branch or a documented compatible base, and record
   its SHA. Fetch and integrate concurrent branch work before pushing. Preserve
   collaborator commits and use normal non-force pushes. For a read-only
   dependency without the branch, record the compatible revision/link used.
3. Implement the smallest complete contract slice across the affected repos.
   Record producer and consumer changes, endpoint/method, credential roles,
   freshness, failure behavior and compatibility where applicable. Use existing
   account/session/signing services and keep Maps resource grants and job/domain
   decisions in Go. A proposed contract can be implemented and verified on the
   integration branches for review. Leave affected privileged or delegated
   capabilities closed outside the fixture while required policy or review is
   outstanding.
4. Build and run affected unit, integration, contract and compatibility suites
   on the exact integration-branch commits. Verify both existing Food Delivery
   behavior and the Maps profile when shared auth, contracts, routing or UI are
   touched. Use the repo's existing tests first. For combined assertions, run
   the appropriate actual Java-to-Go-to-browser or service fixture with owned
   service instances. Use isolated databases, caches and build/package
   repositories where needed to avoid taking ambient JARs or mutable tags.
   Record branch and commit SHA for each participating repo, Maps commit SHA,
   exact shared JAR/image/config digests, test commands, actual results, first
   failures and specific remaining assertions. Keep mocked and native/component
   checks within their demonstrated scope.
5. Push the tested commits and open a review PR from the integration branch if
   none is open. If a PR already uses that head against the intended base, use
   it. Record each linked PR, SHA and dependency order in the Maps handoff or
   procedure checkpoint. Recheck affected tests when review changes a source,
   artifact or contract in the tested composition.

If an original procedure needs only an isolated run of an existing branch
contract, execute that run using exact current artifacts. A defect in Maps
alone receives a Maps fix. When a genuine external policy, access or
infrastructure dependency remains, record the exact blocked assertion and
continue other ready work. Preserve original criteria, evidence requirements,
and independent source, operator, resource and deployment gates.

## Commit messages and PR conversation

Each commit in the four repositories must have a descriptive subject and a
multiline body. Explain the following for that commit.

- The Maps procedure or requirement, affected module/route, and observable
  failure or missing capability that motivated the change.
- The code/configuration changes and why this implementation fits the existing
  contract. Name relevant callers, compatibility implications and security
  behavior, including the success and refusal paths.
- Tests actually run, the relevant outcomes and their scope, plus any
  unverified assertions. Identify dependent repo commits or PRs and any
  configuration, rollout or rollback considerations when applicable.

After every push, add a top-level comment in the GitHub PR conversation
(the Comments tab) with a separately labeled section for **each new commit**.
Use `gh pr comment --body-file` or the equivalent GitHub action. A commit
message or PR description alone does not satisfy the review handoff. Link each
commit, explain the before/after behavior and reasoning, call out the files and
security/compatibility details to inspect, list exact verification commands and
observed outcomes, and give related PRs and the tested cross-repo SHA set.
Report first failures and selective reruns, and label pending checks precisely.
Use the PR description for batch scope and the comments for commit-by-commit
review. Follow each review correction with a new commit and comment. Keep
credentials, raw private payloads and private user identifiers out of Git and
review text.

For each commit in the comment, use the following sections.

1. **Commit and procedure** — permanent commit link, requirement IDs and
   the original assertion being addressed.
2. **Previous behavior and change** — reproduction or observed gap, changed
   files and calls, then the supported behavior with its rationale.
3. **Review focus** — trust/permission boundary, negative paths, consumer and
   default-profile compatibility, and any rollout or rollback implications.
4. **Evidence** — exact branch SHAs and artifact digests, test commands and
   observed results, and any remaining checks. Include dependent PR links
   and integration order where needed.

## Applying the workflow to the remaining PR #14 procedures

Use the [original procedure requirements](../../execution/CURRENT-BATCH.json)
and [review gaps](../../execution/maps-priority/pr-14-review/DECISIONS.md).
Continue public tile and graph work independently. Reuse an exact isolated
current branch fixture for the two-actor checks, session security/outage,
private search and projections, and two-replica revocation. If such a test
exposes a producer or gateway defect, fix it on the relevant branch and retest.
For queued exports, implement the Maps job list and actor/job/revision audit
alongside the existing person execution path. If fulfilling the original worker
assertion requires delegated execution, implement and verify service identity
plus a fresh initiating-user decision through the applicable integration
branches and retain the grant-loss tests on both sides of execution.
