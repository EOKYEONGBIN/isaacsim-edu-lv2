# 프레임 병목 진단 (Isaac Sim 안에서 한 번 실행, 설정은 모두 되돌린다)
#
#   Window > Script Editor 에 아래 한 줄을 붙여 넣고 Run:
#       exec(open(r"<이 파일의 전체 경로>", encoding="utf-8").read())
#   씬을 연 상태 (Play 하지 않은 상태) 에서 실행한다. 약 40초 걸리고, 끝나면 결과가 콘솔(Console 창)에 나온다.
#   결과 문장 전체를 복사해 알려 주면 된다.
#
# 무엇을 재나: 같은 장면을 (1) 지금 설정 (2) 뷰포트 해상도를 아주 작게 (3) 렌더 모드를 가볍게 바꿔 프레임을 잰다.
#   해상도를 줄여도 프레임이 그대로면 GPU 그리기가 병목이 아니다 (CPU·화면 전송·프레임 제한).

import asyncio
import builtins
import os
import subprocess
import time

import carb.settings
import omni.kit.app
import omni.timeline


def _gpu():
    try:
        out = subprocess.run(
            ["nvidia-smi", "--query-gpu=name,utilization.gpu,memory.used,memory.total,clocks.sm,clocks.max.sm,pstate,power.draw,power.limit",
             "--format=csv,noheader"], capture_output=True, text=True, timeout=8).stdout.strip()
        return out
    except Exception as e:
        return "nvidia-smi 실패: %s" % e


async def _fps(n=90):
    app = omni.kit.app.get_app()
    for _ in range(15):
        await app.next_update_async()
    t = time.time()
    for _ in range(n):
        await app.next_update_async()
    return round(n / (time.time() - t), 1)


async def _main():
    from omni.kit.viewport.utility import get_active_viewport
    s = carb.settings.get_settings()
    vp = get_active_viewport()
    res0 = tuple(vp.resolution)
    mode0 = s.get("/rtx/rendermode")
    r = {}
    try:
        r["GPU(측정 전)"] = _gpu()
        r["CPU 코어 수"] = os.cpu_count()
        r["rateLimit(켬/Hz)"] = (s.get("/app/runLoops/main/rateLimitEnabled"), s.get("/app/runLoops/main/rateLimitFrequency"))
        r["vsync"] = s.get("/app/vsync")
        r["렌더 모드"] = mode0
        r["뷰포트 해상도"] = res0
        r["Play 중?"] = omni.timeline.get_timeline_interface().is_playing()
        r["① 지금 설정 fps"] = await _fps()
        r["GPU(측정 중)"] = _gpu()
        vp.resolution = (480, 270)
        r["② 해상도 480x270 fps"] = await _fps()
        vp.resolution = res0
        s.set("/rtx/rendermode", "RaytracedLighting")
        r["③ 렌더 모드 RaytracedLighting fps"] = await _fps()
        s.set("/rtx/rendermode", mode0)
        base, small = r["① 지금 설정 fps"], r["② 해상도 480x270 fps"]
        if small > base * 1.3:
            r["판정"] = "그리기(GPU) 병목: 해상도를 줄이면 프레임이 오른다 → 성능 모드·해상도로 개선 가능"
        else:
            r["판정"] = "그리기 병목 아님: 해상도를 줄여도 프레임이 그대로다 → CPU·화면 전송(원격 접속)·프레임 제한 쪽을 봐야 한다"
    finally:
        try:
            vp.resolution = res0
            s.set("/rtx/rendermode", mode0)
        except Exception:
            pass
        builtins._perf_probe = r
        print("===== perf_probe 결과 =====")
        for k, v in r.items():
            print(k, ":", v)
        print("===========================")


asyncio.ensure_future(_main())
print("perf_probe 시작: 약 40초 뒤 결과가 이 창에 나옵니다 (그동안 Isaac Sim 을 만지지 마세요)")
