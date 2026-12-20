import time
from machine import Pin, PWM
from servo import Servo 

servo1 = Servo(Pin(20), freq=50)
servo2 = Servo(Pin(8), freq=50)

MIN_NS = 500_000
MAX_NS = 2_500_000

try:
    while True:
        servo1.write_angle(1)
        servo2.write_angle(30)
        time.sleep(3)

        servo1.write_angle(90)
        servo2.write_angle(60)
        time.sleep(3)

except KeyboardInterrupt:
    print("Program stopped")
finally:
    servo1.deinit()
    servo2.deinit()
    print("PWM channels released")
