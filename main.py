import utime
import gc

from machine import Pin
from policy_network import policy_forward
from microsim2real.sensors import mpu6050
from microsim2real.actuators import Servo
from microsim2real.calibration import init_actuators
# ==============================
# Configuration
# ==============================

PERIOD_US = 20000  # 50 Hz

DEG_TO_RAD = 0.017453292519943295
RAD_TO_DEG = 57.29577951308232

ACTION_SCALE = 0.08

JOINT_MIN = -1.55
JOINT_MAX = 1.55

DEBUG = True


# ==============================
# Hardware initialization
# ==============================

sensor = mpu6050(
    axis='all',
    scl=Pin(7),
    sda=Pin(6)
)

act0 = Servo(pin=8)
act1 = Servo(pin=20)


# ==============================
# Preallocated buffers
# ==============================

action_values = [0.0, 0.0]
observations = [0.0, 0.0, 0.0, 0.0]


def _clip(x, lo, hi):
    return lo if x < lo else hi if x > hi else x


def observe():

    reading = sensor.read()

    observations[0] = reading['pitch'] * DEG_TO_RAD
    observations[1] = reading['roll'] * DEG_TO_RAD

    observations[2] = action_values[0]
    observations[3] = action_values[1]

    return observations



SERVO0_DIRECTION = 1
SERVO1_DIRECTION = 1

SERVO0_CENTER = 90.0
SERVO1_CENTER = 90.0

RAD_TO_DEG = 180 / 3.141592653589793

def apply_actions(actions):

    a0 = _clip(actions[0], -1.0, 1.0)
    a1 = _clip(actions[1], -1.0, 1.0)

    action_values[0] = _clip(
        action_values[0] + a0 * ACTION_SCALE,
        JOINT_MIN,
        JOINT_MAX
    )

    action_values[1] = _clip(
        action_values[1] + a1 * ACTION_SCALE,
        JOINT_MIN,
        JOINT_MAX
    )

    act0.write(action_values[0] * RAD_TO_DEG + 90.0)
    act1.write(action_values[1] * RAD_TO_DEG + 90.0)




# ==============================
# Main control loop
# ==============================

if __name__ == '__main__':

    init_actuators(act0, act1)

    # Support robot in its calibration orientation
    utime.sleep_ms(2000)

    sensor.calibrate()

    gc.collect()

    counter = 0
    missed_deadlines = 0
    max_execution = 0

    while True:

        start = utime.ticks_us()

        # 1. Read sensors
        obs = observe()

        sensor_end = utime.ticks_us()

        # 2. Neural network inference
        actions = policy_forward(obs)

        inference_end = utime.ticks_us()

        # 3. Update servos
        apply_actions(actions)

        end = utime.ticks_us()

        # Execution time
        elapsed = utime.ticks_diff(end, start)

        max_execution = max(max_execution, elapsed)

        if elapsed > PERIOD_US:
            missed_deadlines += 1

        counter += 1

        # Debug once every 50 iterations
        if DEBUG and counter % 50 == 0:

            print("IMU:",
                  utime.ticks_diff(sensor_end, start)
                  / 1000, "ms")

            print("Inference:",
                  utime.ticks_diff(inference_end, sensor_end)
                  / 1000, "ms")

            print("Servo:",
                  utime.ticks_diff(end, inference_end)
                  / 1000, "ms")

            print("Total:", elapsed / 1000, "ms")

            print("Worst:", max_execution / 1000, "ms")

            print("Missed deadlines:", missed_deadlines)

            print("Free RAM:", gc.mem_free())

            print("Actions:", actions)

            max_execution = 0

        spare = PERIOD_US - utime.ticks_diff(
            utime.ticks_us(), start
        )

        if spare > 0:
            utime.sleep_us(spare)



