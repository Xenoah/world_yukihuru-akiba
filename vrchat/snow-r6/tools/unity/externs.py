"""Check the concrete public Udon APIs required by both scripts against SDK graph metadata."""
import re,hashlib
def externs(world):
    table=set();digests={}
    folder=world/'Editor/Udon/External'
    for module in ('VRC.Udon.Graph.dll','VRC.Udon.VRCGraphModules.dll'):
        binary=(folder/module).read_bytes()
        digests[module]=hashlib.sha256(binary).hexdigest()
        for start in (0,1):
            table.update(re.findall(r'[a-zA-Z0-9_.]{12,}',binary[start:].decode('utf-16-le','ignore')))
    required="""VRCSDKBaseNetworking.__get_LocalPlayer__VRCSDKBaseVRCPlayerApi
VRCSDKBaseUtilities.__IsValid__SystemObject__SystemBoolean
VRCSDKBaseVRCPlayerApi.__GetTrackingData__VRCSDKBaseVRCPlayerApiTrackingDataType__VRCSDKBaseVRCPlayerApiTrackingData
VRCSDKBaseVRCPlayerApi.__SetJumpImpulse__SystemSingle__SystemVoid
VRCSDKBaseVRCPlayerApi.__get_isLocal__SystemBoolean
VRCSDKBaseVRCPlayerApiTrackingData.__get_position__UnityEngineVector3
VRCUdonCommonInterfacesIUdonEventReceiver.__SendCustomEventDelayedFrames__SystemString_SystemInt32_VRCUdonCommonEnumsEventTiming__SystemVoid
VRCUdonCommonInterfacesIUdonEventReceiver.__SendCustomEventDelayedSeconds__SystemString_SystemSingle_VRCUdonCommonEnumsEventTiming__SystemVoid
UnityEngineAudioClip.__get_frequency__SystemInt32
UnityEngineAudioClip.__get_samples__SystemInt32
UnityEngineAudioSource.__Play__SystemVoid
UnityEngineAudioSource.__get_clip__UnityEngineAudioClip
UnityEngineAudioSource.__get_isPlaying__SystemBoolean
UnityEngineAudioSource.__get_timeSamples__SystemInt32
UnityEngineAudioSource.__get_volume__SystemSingle
UnityEngineAudioSource.__get_transform__UnityEngineTransform
UnityEngineAudioSource.__set_timeSamples__SystemInt32__SystemVoid
UnityEngineAudioSource.__set_volume__SystemSingle__SystemVoid
UnityEngineGameObject.__Find__SystemString__UnityEngineGameObject
UnityEngineGameObject.__GetComponent__T
UnityEngineGameObject.__GetComponent__SystemType__UnityEngineComponent
UnityEngineMaterial.__SetFloat__SystemString_SystemSingle__SystemVoid
UnityEngineMathf.__Abs__SystemSingle__SystemSingle
UnityEngineMathf.__Clamp__SystemSingle_SystemSingle_SystemSingle__SystemSingle
UnityEngineMathf.__Lerp__SystemSingle_SystemSingle_SystemSingle__SystemSingle
UnityEngineMathf.__Min__SystemInt32_SystemInt32__SystemInt32
UnityEngineMathf.__Min__SystemSingle_SystemSingle__SystemSingle
UnityEngineMeshRenderer.__get_material__UnityEngineMaterial
UnityEnginePhysics.__Linecast__UnityEngineVector3_UnityEngineVector3_SystemInt32_UnityEngineQueryTriggerInteraction__SystemBoolean
UnityEngineTime.__get_deltaTime__SystemSingle
UnityEngineTime.__get_time__SystemSingle
UnityEngineTransform.__get_position__UnityEngineVector3
UnityEngineTransform.__set_position__UnityEngineVector3__SystemVoid""".splitlines()
    for count in range(2,5):
        vec='UnityEngineVector'+str(count)
        required.append(vec+'.__ctor__'+'_'.join(['SystemSingle']*count)+'__'+vec)
        required.extend(vec+'.__get_'+key+'__SystemSingle' for key in 'xyzw'[:count])
    assert not set(required)-table, sorted(set(required)-table)
    return dict(method='Explicit Udon API signature lookup in SDK graph catalogs. Not a UdonSharp compiler result.',graphs=digests,found=len(required),required=sorted(required))
