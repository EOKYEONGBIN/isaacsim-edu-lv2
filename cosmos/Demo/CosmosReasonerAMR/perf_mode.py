# 성능 모드: 프레임이 낮은 PC·VM 에서 화면 품질을 조금 낮춰 프레임을 올린다 (Isaac Sim 안에서 사용)
#
#   import perf_mode
#   perf_mode.set_on(True)      # 반사·앰비언트 오클루전·반투명을 끄고 뷰포트 해상도를 낮춘다
#   perf_mode.set_on(False)     # 켜기 전 값으로 되돌린다
#
# - 바꾸는 값은 켤 때 builtins 에 기억해 두었다가 끌 때 그대로 되돌린다 (파일·설정 저장소에는 쓰지 않는다).
# - Cosmos 에 보내는 사진은 별도 렌더 프로덕트(1280x720)라서 뷰포트 해상도와 상관없다.
#   다만 반사·AO 를 끄면 사진의 음영이 조금 달라질 수 있으니, 켠 채로 판단이 달라지는지 정확도 시험으로 확인한다.

import builtins

# 켤 때 바꾸는 렌더 설정: 경로 → 값 (모두 화면을 그릴 때만 쓰는 값이다)
RENDER_SETTINGS = {
    "/rtx/reflections/enabled": False,
    "/rtx/ambientOcclusion/enabled": False,
    "/rtx/translucency/enabled": False,
    "/rtx/post/dlss/execMode": 0,            # 0 = Performance (이미 0 이면 그대로)
}
VIEWPORT_RES = (960, 540)                    # 평소 1280x720. 가로세로 0.75배 → 그리는 점 약 56%

_KEY = "_amr_perf_mode"


def is_on():
    return getattr(builtins, _KEY, None) is not None


def set_on(on):
    """True: 성능 모드 켜기. False: 되돌리기. 바뀌었으면 True."""
    import carb.settings
    on = bool(on)
    if on == is_on():
        return False
    s = carb.settings.get_settings()
    if on:
        saved = {"render": {}, "res": None}
        for k, v in RENDER_SETTINGS.items():
            saved["render"][k] = s.get(k)
            s.set(k, v)
        try:
            from omni.kit.viewport.utility import get_active_viewport
            vp = get_active_viewport()
            if vp is not None:
                saved["res"] = tuple(vp.resolution)
                vp.resolution = VIEWPORT_RES
        except Exception:
            pass
        setattr(builtins, _KEY, saved)
    else:
        saved = getattr(builtins, _KEY)
        for k, v in saved["render"].items():
            if v is not None:
                s.set(k, v)
        try:
            if saved["res"] is not None:
                from omni.kit.viewport.utility import get_active_viewport
                vp = get_active_viewport()
                if vp is not None:
                    vp.resolution = saved["res"]
        except Exception:
            pass
        setattr(builtins, _KEY, None)
    return True
