from machine import Pin, SoftI2C
import utime
import math
from .mpu6050 import *


# ---------------------------------------------------------------------------
# High-level wrapper: tilt angles + complementary-filtered pitch/roll.
# ---------------------------------------------------------------------------

class mpu6050:
    def __init__(self, axis='roll', scl=22, sda=21, freq=400000, gyro_scale=1.0):
        self.axis = axis
        self.gyro_scale = gyro_scale
        self.i2c = SoftI2C(scl=Pin(scl), sda=Pin(sda), freq=freq)
        init_mpu6050(self.i2c)
        self.pitch = 0
        self.roll = 0
        self.prev_time = utime.ticks_ms()
        
        # Offsets container
        self.gyro_offset_x = 0.0
        self.gyro_offset_y = 0.0
        self.accel_offset_pitch = 0.0
        self.accel_offset_roll = 0.0

    def calibrate(self, samples=200):
        """
        Calculates stationary errors while flat and subtracts them at runtime.
        Make sure the sensor is completely stable and flat when running this.
        """
        print("Calibrating MPU6050... Please leave it static and flat.")
        gx_sum, gy_sum = 0.0, 0.0
        pitch_sum, roll_sum = 0.0, 0.0
        
        for _ in range(samples):
            data = get_mpu6050_data(self.i2c)
            gx_sum += data['gyro']['x']
            gy_sum += data['gyro']['y']
            
            # Calculate raw structural tilt errors
            tx, ty, _ = self.calculate_tilt_angles(data['accel'])
            roll_sum += tx
            pitch_sum += ty
            utime.sleep_ms(5)
            
        self.gyro_offset_x = gx_sum / samples
        self.gyro_offset_y = gy_sum / samples
        self.accel_offset_roll = roll_sum / samples
        self.accel_offset_pitch = pitch_sum / samples
        self.pitch = 0.0
        self.roll = 0.0
        self.prev_time = utime.ticks_ms()
        print("Calibration successful.")

    def calculate_tilt_angles(self, accel_data):
        x, y, z = accel_data['x'], accel_data['y'], accel_data['z']
        tilt_x = math.atan2(y, math.sqrt(x * x + z * z)) * 180 / math.pi
        tilt_y = math.atan2(-x, math.sqrt(y * y + z * z)) * 180 / math.pi
        tilt_z = math.atan2(z, math.sqrt(x * x + y * y)) * 180 / math.pi
        return tilt_x, tilt_y, tilt_z

    def complementary_filter(self, angle, gyro_rate, accel_angle, dt, alpha=0.96):
        # Reduced alpha slightly to 0.96 for tighter balance control on an ESP32
        gyro_estimate = angle + gyro_rate * dt
        return alpha * gyro_estimate + (1 - alpha) * accel_angle

    def read(self):
        data = get_mpu6050_data(self.i2c)
        curr_time = utime.ticks_ms()
        dt = utime.ticks_diff(curr_time, self.prev_time) / 1000.0
        self.prev_time = curr_time
        if dt <= 0: dt = 0.001

        # 1. Fetch raw geometric tilt angles and subtract static offset errors
        raw_tilt_x, raw_tilt_y, tilt_z = self.calculate_tilt_angles(data['accel'])
        tilt_x = raw_tilt_x - self.accel_offset_roll
        tilt_y = raw_tilt_y - self.accel_offset_pitch

        # 2. Subtract gyro ambient drift errors
        gx = (data['gyro']['x'] - self.gyro_offset_x) * self.gyro_scale
        gy = (data['gyro']['y'] - self.gyro_offset_y) * self.gyro_scale

        # 3. Process calculations
        roll = self.complementary_filter(self.roll, gx, tilt_x, dt)
        pitch = self.complementary_filter(self.pitch, gy, tilt_y, dt)

        self.pitch = pitch
        self.roll = roll

        if self.axis == 'pitch':
            return pitch
        elif self.axis == 'roll':
            return roll
        elif self.axis == 'tilt_x':
            return tilt_x
        elif self.axis == 'tilt_y':
            return tilt_y
        elif self.axis == 'tilt_z':
            return tilt_z
        elif self.axis == 'ax':
            return data['accel']['x']
        elif self.axis == 'ay':
            return data['accel']['y']
        elif self.axis == 'az':
            return data['accel']['z']
        elif self.axis == 'gx':
            return gx
        elif self.axis == 'gy':
            return gy
        elif self.axis == 'gz':
            return data['gyro']['z']
        elif self.axis == 'temp':
            return data['temp']
        elif self.axis == 'all':
            return {
                'pitch': pitch,
                'roll': roll,
                'tilt_x': tilt_x,
                'tilt_y': tilt_y,
                'tilt_z': tilt_z,
                'accel': data['accel'],
                'gyro': {'x': gx, 'y': gy, 'z': data['gyro']['z']},
                'temp': data['temp']
            }
        else:         raise ValueError("Invalid axis.")


