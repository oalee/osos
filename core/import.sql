-- Continuation of tools/v2_import.py's transaction. Dedicated snapshot DB only.
CREATE TEMP TABLE cards ON COMMIT DROP AS
    SELECT doc_item->>'id' AS id, doc_item AS body
    FROM incoming, LATERAL jsonb_array_elements(doc->'items') AS x(doc_item);
ALTER TABLE cards ADD PRIMARY KEY (id);

UPDATE person SET visibility = 'private' WHERE visibility = 'public';
INSERT INTO person (id,kind,display_name,model,visibility)
    SELECT id,kind,display_name,model,'public' FROM incoming,
    LATERAL jsonb_to_recordset(doc->'people') AS p(id text,kind actor_kind,display_name text,model text)
ON CONFLICT (id) DO UPDATE SET kind = excluded.kind, display_name = excluded.display_name,
    model = excluded.model, visibility = 'public';

UPDATE item SET visibility = 'private' WHERE visibility = 'public'
    AND NOT EXISTS (SELECT FROM cards WHERE cards.id = item.id);
INSERT INTO item (id,kind,level,status,visibility)
    SELECT id,body->>'kind',body->>'level',body->>'status','public' FROM cards
ON CONFLICT (id) DO UPDATE SET kind = excluded.kind, level = excluded.level,
    status = excluded.status, visibility = 'public';

-- Compare only with the head: reverting an edit is itself a new revision.
WITH appended AS (
    INSERT INTO revision (item_id,snapshot,made_by,model,on_behalf_of,checked_by,visibility)
        SELECT c.id,c.body,c.body->>'made_by',c.body->>'model',
               c.body->>'on_behalf_of',c.body->>'checked_by','public'
        FROM cards c JOIN item i ON i.id = c.id
        LEFT JOIN revision r ON r.id = i.current_revision
        WHERE r.snapshot IS DISTINCT FROM c.body
    RETURNING id,item_id
), advance AS (
    UPDATE item i SET current_revision = a.id FROM appended a WHERE i.id = a.item_id
    RETURNING a.id
)
INSERT INTO event (revision_id,action,payload)
    SELECT id,'import',jsonb_build_object('source','public snapshot') FROM advance;

-- These tables are projections, rebuilt together to retract removed text, links and tags.
DELETE FROM item_text WHERE visibility = 'public';
INSERT INTO item_text (item_id,lang,title,summary,visibility)
    SELECT id,lang,title,summary,'public' FROM cards,
    LATERAL jsonb_to_recordset(body->'texts') AS t(lang text,title text,summary text);
DELETE FROM link WHERE visibility = 'public';
INSERT INTO link (source,relation,target,state,made_by,model,visibility)
    SELECT source,relation,target,state,made_by,model,'public' FROM incoming,
    LATERAL jsonb_to_recordset(doc->'links') AS l(source text,relation text,target text,
                                                state text,made_by text,model text);
DELETE FROM version WHERE visibility = 'public';
DELETE FROM paper WHERE visibility = 'public';
INSERT INTO paper (item_id,project_id,visibility)
    SELECT source,target,'public' FROM link WHERE relation = 'reports-on' AND visibility = 'public';
INSERT INTO version (paper_id,tag,git_commit,visibility)
    SELECT paper_id,tag,git_commit,'public' FROM incoming,
    LATERAL jsonb_to_recordset(doc->'versions') AS v(paper_id text,tag text,git_commit text);
COMMIT;
