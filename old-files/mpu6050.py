from machine import Pin, I2C
from time import sleep_ms
from math import pi
from struct import unpack_from


class MPU6050:

    ACCEL_SCALE = 9.80665 / 16384.0
    GYRO_SCALE = pi / (180.0 * 32.8)

    def __init__(self, i2c, addr=0x68):

        self.i2c = i2c
        self.addr = addr
        self.buffer = bytearray(14)

        self.gyro_bias = [0.0, 0.0, 0.0]

        # Wake up sensor and select clock
        self._write(0x6B, 0x01)
        sleep_ms(100)

        # Enable digital low-pass filter (~98 Hz gyro)
        self._write(0x1A, 0x02)

        # Sample rate: 1000 / (1 + 1) = 500 Hz
        self._write(0x19, 0x01)

        # Gyroscope range: ±1000 deg/s
        self._write(0x1B, 0x10)

        # Accelerometer range: ±2g
        self._write(0x1C, 0x00)

    def _write(self, register, value):
        self.i2c.writeto_mem(
            self.addr, register, bytes([value])
        )

    def read_raw(self):

        # Read accelerometer, temperature and gyro
        # in a single I2C transaction
        self.i2c.readfrom_mem_into(
            self.addr, 0x3B, self.buffer
        )

        return unpack_from(">7h", self.buffer)

    def read(self):

        ax, ay, az, temp, gx, gy, gz = self.read_raw()

        accel = (
            ax * self.ACCEL_SCALE,
            ay * self.ACCEL_SCALE,
            az * self.ACCEL_SCALE
        )

        gyro = (
            gx * self.GYRO_SCALE - self.gyro_bias[0],
            gy * self.GYRO_SCALE - self.gyro_bias[1],
            gz * self.GYRO_SCALE - self.gyro_bias[2]
        )

        return accel, gyro

    def calibrate_gyro(self, samples=500):

        print("Keep the robot stationary")

        bx, by, bz = 0.0, 0.0, 0.0

        for _ in range(samples):

            data = self.read_raw()

            bx += data[4] * self.GYRO_SCALE
            by += data[5] * self.GYRO_SCALE
            bz += data[6] * self.GYRO_SCALE

            sleep_ms(2)

        self.gyro_bias = [
            bx / samples,
            by / samples,
            bz / samples
        ]

        print("Gyro bias:", self.gyro_bias)

    def read_temperature(self):

        data = self.read_raw()

        return data[3] / 340.0 + 36.53