// Applies verified identity events to local state. Two rules from the vendors' docs:
// 1. Deliveries repeat: remember event IDs and ignore one you've already applied.
// 2. Deliveries arrive out of order: keep the newest state per subject, by the event's own time.
export function createHandler() {
  const seen = new Set();
  const subjects = new Map(); // subject id -> { status, at }
  const handle = ({ eventId, subjectId, status, at }) => {
    if (seen.has(eventId)) return 'duplicate';
    seen.add(eventId);
    const current = subjects.get(subjectId);
    if (current && current.at > at) return 'stale';
    // Same timestamp: order is unknowable from the events alone. Ask the vendor's API for the
    // current object instead of guessing (Stripe's docs: retrieve the object with the API).
    if (current && current.at === at) return 'refetch';
    subjects.set(subjectId, { status, at });
    return 'applied';
  };
  return { handle, statusOf: (id) => subjects.get(id)?.status };
}
