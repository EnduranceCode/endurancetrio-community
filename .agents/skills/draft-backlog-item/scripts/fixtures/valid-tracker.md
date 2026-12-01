---
name: Backlog item
about: Report a problem or propose a change, with the detail needed to implement it
title: 'Sample: reject empty route segments'
labels: 'repo:tracker'
assignees: ''

---

## Description

Target repository: `EnduranceCode/endurancetrio-tracker`.

A route must not be accepted when one of its segments has no coordinates. This fixture is used by
the validator self-test and is not a real backlog item.

### Context

- `endurancetrio-business/src/main/java/com/endurancetrio/business/tracker/dto/RouteDTO.java` — the
  route payload, including its segment list.
- `endurancetrio-business/src/main/java/com/endurancetrio/business/tracker/annotation/RouteSegmentsValid.java`
  — the constraint that validates the segment list.

### Scope

- Reject a `RouteDTO` whose `RouteSegmentDTO` list contains an empty segment.
- Cover the new rule in the tracker's `RouteDTOTest`.

### Out of scope

- Changes to telemetry ingestion or to the community repository.

### Approach

Validate the segment list in the existing `RouteSegmentsValid` constraint, so every entry point
enforces the same rule. Rejected alternative: rejecting blank segments in the REST controller,
because it would leave the service layer able to persist an invalid route.

### Implementation notes

1. Extend the constraint in `RouteSegmentsValid`.
2. Add the empty-segment case to `RouteDTOTest`.
3. Release the change as a `tracker-vX.Y.Z` tag for the community integration.

### Testing

Add a Mockito-free unit test to `RouteDTOTest` that asserts an empty segment is rejected.

### Dependencies

None.

## Acceptance Criteria

- [ ] A route with an empty segment fails validation.
- [ ] A route with complete segments still passes validation.
