SELECT jsonb_build_object(
    'id',i.id,'kind',i.kind,'level',i.level,'status',i.status,
    'texts',COALESCE((
        SELECT jsonb_object_agg(t.lang,jsonb_build_object('title',t.title,'summary',t.summary))
        FROM v2.item_text t WHERE t.item_id=i.id
    ),'{}'),
    'links',COALESCE((
        SELECT jsonb_agg(jsonb_build_object('source',source,'relation',relation,'target',target,
                 'state',state,'made_by',made_by,'model',model) ORDER BY source,relation,target)
        FROM v2.link WHERE source=i.id OR target=i.id
    ),'[]'),
    'revisions',COALESCE((
        SELECT jsonb_agg(jsonb_build_object('id',r.id,'created_at',created_at,
                 'made_by',made_by,'model',model,'on_behalf_of',on_behalf_of,
                 'checked_by',checked_by,'current',r.id=i.current_revision) ORDER BY r.id DESC)
        FROM v2.revision r WHERE r.item_id=i.id
    ),'[]'),
    'versions',COALESCE((
        SELECT jsonb_agg(jsonb_build_object('tag',tag,'commit',git_commit) ORDER BY tag)
        FROM v2.version WHERE paper_id=i.id
    ),'[]')
) FROM v2.item i WHERE i.id=$1
