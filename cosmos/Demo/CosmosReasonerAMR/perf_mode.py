# 성능 모드: 프레임이 낮은 PC·VM 에서 주행하는 동안만 물리와 화면 효과를 조금 낮춰 프레임을 올린다 (Isaac Sim 안에서 사용)
#
#   import perf_mode
#   perf_mode.set_on(True)      # 멈춘 상태에서만: 물리를 CPU 로, 반사·앰비언트 오클루전·반투명 끄기
#   perf_mode.set_on(False)     # 켜기 전 값으로 되돌린다
#
# run_aisle_demo.run() 이 주행을 시작할 때 켜고, 끝나면(도착·정지·실패) 되돌린다. 그래서
#   - 주행하지 않을 때(장면 만들기, 정확도 시험 사진 등)는 원래 화면과 물리 그대로이고,
#   - 장면 파일에 CPU 물리 설정이 저장되는 일이 없다.
# 뷰포트 해상도는 바꾸지 않는다 (예전에는 960x540 으로 낮췄는데, 화면이 선명하지 않아 뺐다).
#
# - 바꾸는 값은 켤 때 builtins 에 기억해 두었다가 끌 때 그대로 되돌린다 (설정 저장소에는 쓰지 않는다).
# - 물리 설정은 Play 중에 바꾸면 물리 연결이 다시 맺어지며 오류가 나므로 타임라인이 멈춘 상태에서만 바꾼다
#   (Play 중이면 아무것도 바꾸지 않고 None 을 돌려준다).
# - 반사·AO 를 끄면 Cosmos 에 보내는 사진의 음영이 조금 달라질 수 있다.
#
# 물리를 CPU 로 바꾸는 까닭: 이 장면은 로봇 1대 + 물체 10여 개뿐이라 GPU 물리의 이득이 없고, GPU 물리는 매 스텝 GPU 와
# 동기화하느라 오히려 느리다 (측정: Play 만 했을 때 약 34 → 42 fps. 가상 GPU(VM)에서는 차이가 더 클 수 있다).

import builtins

# 켤 때 바꾸는 렌더 설정: 경로 → 값 (모두 화면을 그릴 때만 쓰는 값이다)
RENDER_SETTINGS = {
    "/rtx/reflections/enabled": False,
    "/rtx/ambientOcclusion/enabled": False,
    "/rtx/translucency/enabled": False,
    "/rtx/post/dlss/execMode": 0,            # 0 = Performance (이미 0 이면 그대로)
}
# 켤 때 바꾸는 물리 장면 속성 (PhysicsScene 프림): 속성 → 값
PHYSICS_ATTRS = {
    "physxScene:enableGPUDynamics": False,
    "physxScene:broadphaseType": "MBP",      # GPU 대신 CPU 광역 충돌 검사
}

_KEY = "_amr_perf_mode"


def is_on():
    return getattr(builtins, _KEY, None) is not None


def _physics_scene():
    import omni.usd
    from pxr import UsdPhysics
    stage = omni.usd.get_context().get_stage()
    if stage is None:
        return None
    for p in stage.Traverse():
        if p.IsA(UsdPhysics.Scene):
            return p
    return None


def set_on(on):
    """True: 성능 모드 켜기. False: 되돌리기. 바뀌었으면 True, 이미 그 상태면 False,
    Play 중이라 바꾸지 못했으면 None."""
    import carb.settings
    import omni.timeline
    on = bool(on)
    if on == is_on():
        return False
    if not omni.timeline.get_timeline_interface().is_stopped():
        return None
    s = carb.settings.get_settings()
    if on:
        saved = {"render": {}, "physics": {}}
        for k, v in RENDER_SETTINGS.items():
            saved["render"][k] = s.get(k)
            s.set(k, v)
        try:
            scene = _physics_scene()
            if scene is not None:
                for name, v in PHYSICS_ATTRS.items():
                    a = scene.GetAttribute(name)
                    if a and a.IsValid():
                        saved["physics"][name] = a.Get()
                        a.Set(v)
        except Exception:
            pass
        setattr(builtins, _KEY, saved)
    else:
        saved = getattr(builtins, _KEY)
        for k, v in saved["render"].items():
            if v is not None:
                s.set(k, v)
        try:
            scene = _physics_scene()
            if scene is not None:
                for name, v in saved.get("physics", {}).items():
                    a = scene.GetAttribute(name)
                    if a and a.IsValid() and v is not None:
                        a.Set(v)
        except Exception:
            pass
        setattr(builtins, _KEY, None)
    return True
