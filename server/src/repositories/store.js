const store = {
  organizations: [],
  invitations: [],
  teams: [],
  projects: [],
  milestones: [],
  tasks: [],
  comments: [],
  activities: [],
  seq: 1,
};

function nextId(prefix) {
  const id = `${prefix}_${store.seq}`;
  store.seq += 1;
  return id;
}

function recordActivity({ orgId, actorRole, action, entityType, entityId }) {
  const entry = {
    id: nextId("act"),
    orgId,
    actorRole,
    action,
    entityType,
    entityId,
    createdAt: new Date().toISOString(),
  };
  store.activities.push(entry);
  return entry;
}

function resetStore() {
  store.organizations = [];
  store.invitations = [];
  store.teams = [];
  store.projects = [];
  store.milestones = [];
  store.tasks = [];
  store.comments = [];
  store.activities = [];
  store.seq = 1;
}

module.exports = { store, nextId, recordActivity, resetStore };