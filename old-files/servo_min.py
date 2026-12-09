import time
from machine import Pin, PWM

servo1 = PWM(Pin(20), freq=50)
servo2 = PWM(Pin(8), freq=50)

MIN_NS = 500_000
MAX_NS = 2_500_000

def set_angle(servo, angle):
    angle = max(0, min(180, angle))

    pulse_ns = int(
        MIN_NS + (angle / 180) * (MAX_NS - MIN_NS)
    )

    servo.duty_ns(pulse_ns)

try:
    while True:
        set_angle(servo1, 1)
        set_angle(servo1, 90)
        time.sleep(3)

        set_angle(servo2, 90)
        set_angle(servo2, 108)
        time.sleep(3)

except KeyboardInterrupt:
    print("Program stopped")

finally:
    servo1.deinit()
    servo2.deinit()

    Pin(20, Pin.OUT).value(0)
    Pin(8, Pin.OUT).value(0)

    print("PWM channels released")
