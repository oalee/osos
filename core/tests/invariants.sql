-- Only for the disposable test cluster, after two identical imports.
SET search_path = v2, pg_catalog;
INSERT INTO person (id,kind,display_name) VALUES ('hidden','human','Invisible');
INSERT INTO item (id,kind) VALUES ('private','idea');
INSERT INTO item_text VALUES ('private','en','Invisible',NULL,'public');
INSERT INTO link (source,relation,target,state,visibility)
    VALUES ('osos/I-003','supports','private','recorded','public');
INSERT INTO revision (item_id,snapshot,visibility) VALUES ('private','{}','public');
INSERT INTO revision (item_id,snapshot,made_by,visibility) VALUES ('osos/I-003','{}','hidden','public');
INSERT INTO "grant" VALUES ('codex','ai','osos/I-003','draft');
INSERT INTO "grant" VALUES ('maintainer','human','osos/I-003','decide');
INSERT INTO proposal (item_id,base_revision,change,made_by)
    SELECT id,current_revision,'{}','codex' FROM item WHERE id='osos/I-003';

DO $$
BEGIN
    BEGIN
        INSERT INTO "grant" VALUES ('codex','ai','osos/I-003','decide');
        RAISE EXCEPTION 'AI deciding grant allowed';
    EXCEPTION WHEN check_violation THEN NULL;
    END;
    BEGIN
        INSERT INTO "grant" VALUES ('codex','human','osos/I-003','maintain');
        RAISE EXCEPTION 'spoofed human allowed';
    EXCEPTION WHEN foreign_key_violation THEN NULL;
    END;
    BEGIN
        INSERT INTO decision (proposal_id,made_by,verdict,reason)
            SELECT id,'codex','accept','test' FROM proposal;
        RAISE EXCEPTION 'AI verdict allowed';
    EXCEPTION WHEN foreign_key_violation THEN NULL;
    END;
    BEGIN
        INSERT INTO revision (item_id,snapshot,checked_by) VALUES ('osos/I-003','{}','codex');
        RAISE EXCEPTION 'AI check allowed';
    EXCEPTION WHEN foreign_key_violation THEN NULL;
    END;
    BEGIN
        UPDATE revision SET snapshot='{}';
        RAISE EXCEPTION 'mutable revision' USING ERRCODE='23514';
    EXCEPTION WHEN raise_exception THEN NULL;
    END;
    BEGIN
        DELETE FROM event;
        RAISE EXCEPTION 'mutable event' USING ERRCODE='23514';
    EXCEPTION WHEN raise_exception THEN NULL;
    END;
    BEGIN
        TRUNCATE event;
        RAISE EXCEPTION 'truncate event' USING ERRCODE='23514';
    EXCEPTION WHEN raise_exception THEN NULL;
    END;
END $$;

SET ROLE preview;
DO $$
BEGIN
    IF EXISTS (SELECT FROM item WHERE id='private')
        OR EXISTS (SELECT FROM person WHERE id='hidden')
        OR EXISTS (SELECT FROM link WHERE target='private')
        OR EXISTS (SELECT FROM item_text WHERE item_id='private')
        OR EXISTS (SELECT id FROM revision WHERE item_id='private' OR made_by='hidden')
        OR NOT EXISTS (SELECT FROM item WHERE id='osos/I-003')
        OR has_column_privilege('v2.revision','snapshot','SELECT')
        OR has_table_privilege('v2.review','SELECT')
        OR has_table_privilege('v2.item','UPDATE')
    THEN RAISE EXCEPTION 'public reader boundary failed';
    END IF;
END $$;
RESET ROLE;
