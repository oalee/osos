-- Apply once to an empty, disposable database as its owner.
CREATE SCHEMA v2;
SET search_path = v2, pg_catalog;
CREATE ROLE osos_v2_reader NOLOGIN;
GRANT USAGE ON SCHEMA v2 TO osos_v2_reader;

CREATE TYPE audience AS ENUM ('private', 'public');
CREATE TYPE actor_kind AS ENUM ('human', 'ai');

CREATE TABLE person (
    id text PRIMARY KEY,
    kind actor_kind NOT NULL,
    display_name text NOT NULL,
    model text,
    visibility audience NOT NULL DEFAULT 'private',
    UNIQUE (id, kind),
    CHECK (kind = 'ai' OR model IS NULL)
);

CREATE TABLE credential (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    person_id text NOT NULL REFERENCES person,
    method text NOT NULL,
    verifier bytea NOT NULL,
    visibility audience NOT NULL DEFAULT 'private' CHECK (visibility = 'private')
);
CREATE TABLE session (
    token_hash bytea PRIMARY KEY,
    person_id text NOT NULL REFERENCES person,
    expires_at timestamptz NOT NULL,
    visibility audience NOT NULL DEFAULT 'private' CHECK (visibility = 'private')
);

CREATE TABLE item (
    id text COLLATE "C" PRIMARY KEY,
    kind text NOT NULL,
    level text CHECK (level IN ('open-science', 'world', 'project')),
    status text,
    current_revision bigint,
    visibility audience NOT NULL DEFAULT 'private'
);
CREATE INDEX item_filter ON item (kind, level, id);
CREATE INDEX item_kind ON item (kind, id);

CREATE TABLE "grant" (
    person_id text NOT NULL,
    kind actor_kind NOT NULL,
    scope text NOT NULL REFERENCES item,
    role text NOT NULL CHECK (role IN ('draft', 'review', 'decide', 'maintain')),
    visibility audience NOT NULL DEFAULT 'private' CHECK (visibility = 'private'),
    PRIMARY KEY (person_id, scope, role),
    FOREIGN KEY (person_id, kind) REFERENCES person (id, kind),
    CHECK (kind = 'human' OR role IN ('draft', 'review'))
);

CREATE TABLE item_text (
    item_id text REFERENCES item,
    lang text,
    title text NOT NULL,
    summary text,
    visibility audience NOT NULL DEFAULT 'private',
    PRIMARY KEY (item_id, lang)
);

CREATE TABLE revision (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    item_id text NOT NULL REFERENCES item,
    created_at timestamptz NOT NULL DEFAULT now(),
    snapshot jsonb NOT NULL,
    made_by text REFERENCES person,
    model text,
    on_behalf_of text REFERENCES person,
    checked_by text,
    checker_kind actor_kind GENERATED ALWAYS AS ('human'::actor_kind) STORED,
    FOREIGN KEY (checked_by, checker_kind) REFERENCES person (id, kind),
    visibility audience NOT NULL DEFAULT 'private',
    UNIQUE (item_id, id)
);
ALTER TABLE item ADD FOREIGN KEY (id, current_revision) REFERENCES revision (item_id, id);

CREATE TABLE link (
    source text COLLATE "C" REFERENCES item,
    relation text,
    target text COLLATE "C" REFERENCES item,
    state text NOT NULL CHECK (state IN ('recorded', 'proposed', 'accepted')),
    made_by text REFERENCES person,
    model text,
    visibility audience NOT NULL DEFAULT 'private',
    PRIMARY KEY (source, relation, target)
);
CREATE INDEX link_reverse ON link (target, source);

CREATE TABLE paper (
    item_id text PRIMARY KEY REFERENCES item,
    project_id text NOT NULL REFERENCES item,
    visibility audience NOT NULL DEFAULT 'private'
);
CREATE TABLE version (
    paper_id text REFERENCES paper,
    tag text,
    git_commit text NOT NULL CHECK (git_commit ~ '^[0-9a-f]{40}$'),
    visibility audience NOT NULL DEFAULT 'private',
    PRIMARY KEY (paper_id, tag)
);
CREATE TABLE block (
    paper_id text REFERENCES paper,
    anchor text,
    visibility audience NOT NULL DEFAULT 'private',
    PRIMARY KEY (paper_id, anchor)
);

CREATE TABLE proposal (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    item_id text NOT NULL,
    base_revision bigint NOT NULL,
    FOREIGN KEY (item_id, base_revision) REFERENCES revision (item_id, id),
    anchor text,
    FOREIGN KEY (item_id, anchor) REFERENCES block (paper_id, anchor),
    change jsonb NOT NULL,
    made_by text NOT NULL REFERENCES person,
    on_behalf_of text REFERENCES person,
    visibility audience NOT NULL DEFAULT 'private'
);
CREATE TABLE review (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    proposal_id bigint NOT NULL REFERENCES proposal,
    made_by text NOT NULL REFERENCES person,
    body text NOT NULL,
    visibility audience NOT NULL DEFAULT 'private'
);
CREATE TABLE note (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    item_id text NOT NULL REFERENCES item,
    made_by text NOT NULL REFERENCES person,
    body text NOT NULL,
    visibility audience NOT NULL DEFAULT 'private'
);
CREATE TABLE decision (
    proposal_id bigint PRIMARY KEY REFERENCES proposal,
    made_by text NOT NULL,
    kind actor_kind NOT NULL DEFAULT 'human' CHECK (kind = 'human'),
    FOREIGN KEY (made_by, kind) REFERENCES person (id, kind),
    verdict text NOT NULL CHECK (verdict IN ('accept', 'return', 'reject')),
    reason text NOT NULL CHECK (btrim(reason) <> ''),
    visibility audience NOT NULL DEFAULT 'private'
);
CREATE TABLE assessment (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    claim_revision bigint NOT NULL REFERENCES revision,
    made_by text NOT NULL REFERENCES person,
    evidence text NOT NULL,
    verdict text NOT NULL,
    visibility audience NOT NULL DEFAULT 'private'
);
CREATE TABLE event (
    id bigint GENERATED ALWAYS AS IDENTITY PRIMARY KEY,
    revision_id bigint REFERENCES revision,
    created_at timestamptz NOT NULL DEFAULT now(),
    action text NOT NULL,
    made_by text REFERENCES person,
    on_behalf_of text REFERENCES person,
    checked_by text,
    checker_kind actor_kind GENERATED ALWAYS AS ('human'::actor_kind) STORED,
    FOREIGN KEY (checked_by, checker_kind) REFERENCES person (id, kind),
    payload jsonb NOT NULL DEFAULT '{}',
    visibility audience NOT NULL DEFAULT 'private'
);

CREATE FUNCTION v2.reject_change() RETURNS trigger LANGUAGE plpgsql AS $$
BEGIN
    RAISE EXCEPTION '% is append-only', TG_TABLE_NAME;
END $$;
CREATE TRIGGER immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON revision
    FOR EACH STATEMENT EXECUTE FUNCTION v2.reject_change();
CREATE TRIGGER immutable BEFORE UPDATE OR DELETE OR TRUNCATE ON event
    FOR EACH STATEMENT EXECUTE FUNCTION v2.reject_change();

-- The owner imports. All other roles default to deny, even after an accidental GRANT.
DO $$
DECLARE t text;
BEGIN
    FOREACH t IN ARRAY ARRAY['person','credential','session','grant','item','item_text',
        'revision','link','paper','version','block','proposal','review','note',
        'decision','assessment','event']
    LOOP
        EXECUTE format('ALTER TABLE v2.%I ENABLE ROW LEVEL SECURITY', t);
    END LOOP;
END $$;
GRANT SELECT ON item, person, item_text, link, paper, version TO osos_v2_reader;
-- No raw snapshot access: historical titles or links may have been withdrawn.
GRANT SELECT (id,item_id,created_at,made_by,model,on_behalf_of,checked_by,visibility)
    ON revision TO osos_v2_reader;
CREATE POLICY read_item ON item FOR SELECT TO osos_v2_reader USING (visibility = 'public');
CREATE POLICY read_person ON person FOR SELECT TO osos_v2_reader USING (visibility = 'public');
CREATE POLICY read_text ON item_text FOR SELECT TO osos_v2_reader USING
    (visibility = 'public' AND EXISTS (SELECT FROM item WHERE id = item_id));
CREATE POLICY read_revision ON revision FOR SELECT TO osos_v2_reader USING
    (visibility = 'public' AND EXISTS (SELECT FROM item WHERE id = item_id)
     AND (made_by IS NULL OR EXISTS (SELECT FROM person WHERE id = made_by))
     AND (on_behalf_of IS NULL OR EXISTS (SELECT FROM person WHERE id = on_behalf_of))
     AND (checked_by IS NULL OR EXISTS (SELECT FROM person WHERE id = checked_by)));
CREATE POLICY read_link ON link FOR SELECT TO osos_v2_reader USING
    (visibility = 'public' AND EXISTS (SELECT FROM item WHERE id = source)
     AND EXISTS (SELECT FROM item WHERE id = target)
     AND (made_by IS NULL OR EXISTS (SELECT FROM person WHERE id = made_by)));
CREATE POLICY read_paper ON paper FOR SELECT TO osos_v2_reader USING
    (visibility = 'public' AND EXISTS (SELECT FROM item WHERE id = item_id)
     AND EXISTS (SELECT FROM item WHERE id = project_id));
CREATE POLICY read_version ON version FOR SELECT TO osos_v2_reader USING
    (visibility = 'public' AND EXISTS (SELECT FROM paper WHERE item_id = paper_id));
RESET search_path;
