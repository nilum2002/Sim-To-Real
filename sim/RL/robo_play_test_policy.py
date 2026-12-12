import time
from pathlib import Path

import mujoco.viewer
import numpy as np
from stable_baselines3 import PPO

from robo1_env import Robo1GetupEnv

SCRIPT_DIR = Path(__file__).resolve().parent
MODEL_PATH = SCRIPT_DIR / "robo1_getup_ppo.zip"


def resolve_xml_path() -> Path:
    """Find robo1.xml next to this script or under SelfRisingRobot/RL."""
    candidates = [
        SCRIPT_DIR / "robo1.xml",
        SCRIPT_DIR.parent.parent / "SelfRisingRobot" / "RL" / "robo1.xml",
    ]
    for path in candidates:
        if path.exists():
            return path
    raise FileNotFoundError(
        f"robo1.xml not found in: {', '.join(str(p) for p in candidates)}"
    )


def eval_pose(model, env, pose, viewer=None):
    obs, _ = env.reset(options={"pose": pose})
    step_dt = env.model.opt.timestep * env.frame_skip

    if viewer is not None:
        viewer.sync()

    best = {"upright": -1.0}
    final_info = {}
    for step in range(env.max_steps):
        if viewer is not None and not viewer.is_running():
            break
        t0 = time.perf_counter()
        action, _ = model.predict(obs, deterministic=True)
        obs, reward, terminated, truncated, info = env.step(action)
        if info["upright"] > best["upright"]:
            best = {
                "step": step,
                "upright": info["upright"],
                "servo_angles": info["servo_angles"],
                "target": info["target"],
                "goal_pose": info["goal_pose"],
            }
        final_info = info
        if viewer is not None:
            viewer.sync()
            remaining = step_dt - (time.perf_counter() - t0)
            if remaining > 0:
                time.sleep(remaining)
        if terminated or truncated:
            break

    return best, final_info


def main():
    if not MODEL_PATH.exists():
        raise FileNotFoundError(
            f"{MODEL_PATH} is missing. Train or pretrain first."
        )

    xml_path = resolve_xml_path()
    env = Robo1GetupEnv(str(xml_path))
    model = PPO.load(str(MODEL_PATH.with_suffix("")), env=env, device="cpu")

    with mujoco.viewer.launch_passive(env.model, env.data) as viewer:
        for pose in ("roll_pos", "roll_neg", "pitch_pos", "pitch_neg"):
            if not viewer.is_running():
                break
            best, final_info = eval_pose(model, env, pose, viewer=viewer)
            print("pose", pose)
            print("best", best)
            if final_info:
                print(
                    "final",
                    {
                        "upright": final_info.get("upright"),
                        "servo_angles": np.round(final_info.get("servo_angles"), 5),
                        "target": np.round(final_info.get("target"), 5),
                        "goal_pose": final_info.get("goal_pose"),
                        "success_count": final_info.get("success_count"),
                    },
                )
            time.sleep(0.5)


if __name__ == "__main__":
    main()
