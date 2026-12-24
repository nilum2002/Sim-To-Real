## RL training and Simulation in MuJoCo

## PPO interaction loop

The PPO policy observes the robot state and chooses two servo target adjustments. The MuJoCo environment applies those actions, advances the simulation, and returns the next observation and reward.

```mermaid
flowchart LR
    P["PPO agent<br/>Stable-Baselines3"]
    E["Robot environment<br/>Gymnasium + MuJoCo"]
    P -->|"Action aₜ<br/>2 servo adjustments, each in [-1, 1]"| E
    E -->|"Observation sₜ₊₁<br/>roll, pitch, servo targets"| P
    E -->|"Reward rₜ₊₁<br/>upright progress, stability, posture"| P
```

# File Structure

- `robo1.xml` — MuJoCo robot model and ground setup.
- `assets/` — STL 3D meshes for the robot parts.
- `robot_env.py` — Gymnasium RL environment (`Robo1GetupEnv`).
- `getup_reference.py` — Hard-coded getup waypoint sequences for each fallen pose.
- `robot_get_up.py` — Runs the hard-coded getup sequence in the MuJoCo viewer.
- `robo_play_test_policy.py` — Evaluates and visualizes the trained PPO policy.
- `robo1_getup_ppo.zip` — Trained PPO model checkpoint.
- `train.py` — Training script.
- `__init__.py` — Package marker.

# How Rewards Work in RL

The reward function guides the robot from a fallen pose to a stable upright stand by combining positive rewards for standing progress with penalties for tilt, motion, and non-neutral posture. Once `upright > 0.65`, a `stand_gate` factor activates the neutral-posture and height penalties so the robot settles cleanly into its standing pose.

## 1. Reward Function

$$
R_t = 2U_t + 8(U_t - U_{t-1}) - \sum C_i + 5I_{\text{goal}}
$$

Where:
- $U_t$ — Current upright value.
- $U_{t-1}$ — Previous upright value.
- $C_i$ — Individual penalties.
- $I_{\text{goal}}$ — `1` if the robot achieves the goal pose, otherwise `0`.

## 2. All Reward Components

| Reward component | Weight | Purpose |
| --- | --- | --- |
| Upright reward | +2.0 | Encourage standing upright |
| Upright progress | +8.0 | Encourage recovery movement |
| Tilt penalty | -0.2 | Minimize roll and pitch |
| Servo zero penalty | -0.5 | Return servos to neutral |
| Target zero penalty | -0.2 | Return target angles to zero |
| Height penalty | -5.0 | Achieve correct standing height |
| Body velocity penalty | -0.01 | Reduce unstable body movement |
| Servo velocity penalty | -0.005 | Reduce rapid servo movement |
| Action penalty | -0.005 | Discourage excessive control inputs |
| Servo motion penalty | -0.02 | Minimize target angle changes |
| Goal pose bonus | +5.0 | Reward successful standing |
