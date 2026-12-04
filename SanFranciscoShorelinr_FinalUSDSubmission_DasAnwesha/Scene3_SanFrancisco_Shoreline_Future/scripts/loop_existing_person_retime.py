"""Keep the existing test person's idle motion through a 0..1940 timeline.

Animates a slower ping-pong version of the existing skeletal clip. Only USD
opinions on this stage's existing character are created; source files remain
unchanged. Intended to run on the new timeline, not before a project save.
"""
from pxr import Sdf, Usd, UsdSkel

ANIM = '/Person_Promenade_Test/Character/party_m_0001/ManRoot/Party_M_0001/Party_M_0001/Party_M_0001/Animation'
NAMES = ('rotations', 'scales', 'translations')

def prepare_person_loop(stage):
    """Return an in-memory plan, or None if the optional person is absent."""
    if not stage:
        raise RuntimeError('No open stage.')
    root = stage.GetRootLayer()
    if stage.GetEditTarget().GetLayer() != root or not root.permissionToEdit:
        raise RuntimeError('Set the editable root layer before adding the person loop.')
    if abs(stage.GetTimeCodesPerSecond()-60.0)>1e-6:
        raise RuntimeError('Expected 60 time codes per second.')
    if not stage.GetPrimAtPath('/Person_Promenade_Test'):
        print('Existing test person absent; person animation unchanged.')
        return None
    prim = stage.GetPrimAtPath(ANIM)
    if not prim or not prim.IsA(UsdSkel.Animation):
        raise RuntimeError('The expected person animation was not found.')
    attrs=[]
    source_times=[float(i) for i in range(512)]
    for name in NAMES:
        a=prim.GetAttribute(name)
        if not a or a.GetTimeSamples()!=source_times:
            raise RuntimeError('Person clip differs or was already looped: '+name)
        if root.GetAttributeAtPath(a.GetPath()):
            raise RuntimeError('Existing root animation opinion on '+name+'; no changes made.')
        stack=a.GetPropertyStack()
        layer_stack=stage.GetLayerStack(includeSessionLayers=True)
        root_index=layer_stack.index(root)
        if not stack or (stack[0].layer in layer_stack and layer_stack.index(stack[0].layer)<root_index):
            raise RuntimeError('A session layer controls the person: '+name)
        values=[a.Get(Usd.TimeCode(t)) for t in source_times]
        if any(v is None for v in values):
            raise RuntimeError('Could not read person clip: '+name)
        attrs.append((a,values))
    # Save the pre-existing prim-spec set for narrowly scoped cleanup.
    chain=[]
    p=Sdf.Path(ANIM)
    while p != Sdf.Path.absoluteRootPath:
        chain.append((p,bool(root.GetPrimAtPath(p))))
        p=p.GetParentPath()
    return {'stage':stage,'root':root,'attrs':attrs,'chain':chain,'written':[]}

def rollback_person_loop(plan):
    if plan is None:
        return
    root=plan['root']
    for path in reversed(plan['written']):
        spec=root.GetAttributeAtPath(path)
        owner=root.GetPrimAtPath(path.GetPrimPath())
        if spec and owner:
            owner.RemoveProperty(spec)
    plan['written'].clear()
    # Remove only specs created by this operation and only if now inert.
    for path,existed in plan['chain']:
        spec=root.GetPrimAtPath(path)
        if not existed and spec and spec.IsInert():
            root.ScheduleRemoveIfInert(spec)

def apply_person_loop(plan):
    if plan is None:
        return
    stage=plan['stage']
    root=plan['root']
    attrs=plan['attrs']
    if stage.GetEditTarget().GetLayer()!=root:
        raise RuntimeError('The edit target changed before adding the person loop.')
    if plan['written']:
        raise RuntimeError('The person loop was already applied.')
    for attr,values in attrs:
        if root.GetAttributeAtPath(attr.GetPath()):
            raise RuntimeError('A person animation opinion was added after preflight.')
    try:
        for attr,values in attrs:
            plan['written'].append(attr.GetPath())
            for i in range(512):
                if not attr.Set(values[i],Usd.TimeCode(i*970.0/511.0)):
                    raise RuntimeError('Could not author person motion.')
            for i in range(510,-1,-1):
                if not attr.Set(values[i],Usd.TimeCode(1940.0-i*970.0/511.0)):
                    raise RuntimeError('Could not author person return motion.')
        for attr,values in attrs:
            if attr.Get(Usd.TimeCode(0))!=values[0] or attr.Get(Usd.TimeCode(970))!=values[511] or attr.Get(Usd.TimeCode(1940))!=values[0]:
                raise RuntimeError('Person motion post-check failed.')
    except Exception:
        rollback_person_loop(plan)
        print('Person motion update failed; newly created root opinions removed.')
        raise
    print('Person motion retimed to a slow 0–970–1940 ping-pong cycle.')
    print('Source character assets remain unchanged; preview the idle gesture.')

def loop_existing_person(stage):
    plan=prepare_person_loop(stage)
    apply_person_loop(plan)
    return plan

if __name__=='__main__':
    import omni.usd
    loop_existing_person(omni.usd.get_context().get_stage())
