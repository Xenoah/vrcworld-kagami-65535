"""Optional compatibility preflight, using original VRChat SDK 3.10.7 archives.
Read public member metadata only. Does not run or redistribute SDK code.
Usage: python Tests/sdk_surface.py <worlds.zip> <base.zip>
"""
import hashlib,json,re,sys,zipfile
from pathlib import Path
import dnfile

expected={
    'worlds':'be95c256bd98693cd64e3d5735dbe528f82cdd7f25308e07199350c788417aff',
    'base':'da629dd08857007ad8f1dcb26938a17a9d673a74b6a3f664f384f3e17f352171',
}
assert len(sys.argv)==3,'Supply the two unmodified official SDK 3.10.7 archives'
archives={}
for package,path in zip(expected,sys.argv[1:]):
    assert hashlib.sha256(Path(path).read_bytes()).hexdigest()==expected[package]
    z=zipfile.ZipFile(path);manifest=json.loads(z.read('package.json').decode('utf-8-sig'))
    assert manifest['name']=='com.vrchat.'+package and manifest['version']=='3.10.7'
    archives[package]=z
    print('Official archive hash matched',manifest['name'],manifest['version'])

for name,methods in {
    'UdonSharpBehaviour.cs':['InputGrab','OnPlayerJoined','OnPlayerLeft','Interact','OnDeserialization','OnPlayerRestored','OnPlayerTriggerEnter','OnPlayerRespawn','SendCustomNetworkEvent','SendCustomEventDelayedSeconds','RequestSerialization'],
    'UdonSharpEditorUtility.cs':['CopyProxyToUdon'],
    'UdonSharpComponentExtensions.cs':['AddUdonSharpComponent']
}.items():
    src=archives['worlds']
    raw=src.read(next(k for k in src.namelist() if k.endswith('/'+name))).decode('utf-8-sig')
    if name=='UdonSharpBehaviour.cs':
        assert 'public string InteractionText { get; set; }' in raw
        assert re.search(r'public void SendCustomNetworkEvent\(NetworkEventTarget target,\s*string eventName,\s*object parameter0\)',raw)
        print('Owner events with one payload parameter are declared')
    for method in methods:
        assert re.search(r'public [^\n{]*?\b'+method+r'(?:<T>)?\(',raw),method
    print(name,len(methods),'public API names present')

api={}
for package,lib in [('worlds','VRCSDK3'),('base','VRCSDKBase'),('worlds','VRC.Udon.Common')]:
    z=archives[package]
    dll=z.read(next(k for k in z.namelist() if k.endswith('/'+lib+'.dll')))
    reader=dnfile.dnPE(data=dll)
    for t in reader.net.mdtables.TypeDef:
        methods={(str(m.row.Name),len(m.row.ParamList)) for m in t.MethodList if m.row.Flags.mdPublic}
        fields={str(m.row.Name) for m in t.FieldList if m.row.Flags.fdPublic}
        api[str(t.TypeNamespace)+'.'+str(t.TypeName)]=methods,fields

for key,methods,fields in [
    ('VRC.SDK3.UdonNetworkCalling.NetworkCallableAttribute',[('.ctor',1)],[]),
    ('VRC.SDK3.Persistence.PlayerData',[('SetInt',2),('TryGetInt',3)],[]),
    ('VRC.SDK3.Components.VRCSceneDescriptor',[('.ctor',0)],[]),
    ('VRC.SDKBase.VRC_SceneDescriptor',[],['spawns','spawnRadius','ReferenceCamera','RespawnHeightY']),
    ('VRC.SDKBase.VRCPlayerApi',[('GetPlayers',1),('GetPlayerCount',0),('get_playerId',0),('GetPosition',0),('GetTrackingData',1),('GetRotation',0),('SetVelocity',1),('GetJumpImpulse',0),('SetJumpImpulse',1),('IsUserInVR',0),('TeleportTo',2),('IsPlayerGrounded',0)],['isLocal','displayName']),
    ('VRC.SDKBase.Networking',[('get_LocalPlayer',0),('IsOwner',1),('GetServerTimeInSeconds',0)],[]),
    ('VRC.SDKBase.Utilities',[('IsValid',1)],[]),
    ('VRC.Udon.Common.UdonInputEventArgs',[],['handType']),
    ('VRC.Udon.Common.HandType',[],['LEFT','RIGHT']),
    ('VRC.Udon.Common.Interfaces.NetworkEventTarget',[],['Owner']),
]:
    actual,public_fields=api[key]
    assert set(methods)<=actual and set(fields)<=public_fields,key
    print(key,'member names and arities present')
# Check complete public extern signatures, including the array overload,
# in the official Udon graph registries. No DLL or SDK code is executed.
for lib,expected_nodes in {
    'VRC.Udon.VRCGraphModules':{
        'VRCSDKBaseVRCPlayerApi':['GetPlayerCount__SystemInt32','GetPlayers__VRCSDKBaseVRCPlayerApiArray__VRCSDKBaseVRCPlayerApiArray',
            'get_displayName__SystemString','get_playerId__SystemInt32','get_isLocal__SystemBoolean','GetPosition__UnityEngineVector3',
            'GetJumpImpulse__SystemSingle','SetJumpImpulse__SystemSingle__SystemVoid']},
    'VRC.Udon.Graph':{
        'TMProTMP_Text':['get_text__SystemString','set_text__SystemString__SystemVoid','set_fontSize__SystemSingle__SystemVoid'],
        'UnityEngineMeshRenderer':['set_enabled__SystemBoolean__SystemVoid'],
        'SystemString':['Replace__SystemString_SystemString__SystemString']}
}.items():
    z=archives['worlds']
    data=z.read(next(n for n in z.namelist() if n.endswith('/'+lib+'.dll')))
    for key,nodes in expected_nodes.items():
        for name in nodes:
            signature=key+'.__'+name
            assert signature.encode('utf-16le') in data,signature
        print('Udon registry',key,len(nodes),'signatures present')
print('Static SDK preflight passed. No Unity import, type resolution, Udon translation, network or client run.')
