# ---------------------------------------------------------------------------
# Low-level MPU6050 driver: direct I2C register access, no external library.
# ---------------------------------------------------------------------------

MPU6050_ADDR = 0x68
PWR_MGMT_1 = 0x6B
CONFIG = 0x1A        # Register address for DLPF configuration
ACCEL_XOUT_H = 0x3B  # first of 14 contiguous bytes: accel(6) temp(2) gyro(6)

ACCEL_SCALE = 16384.0  # LSB per g, at +/-2g range (sensor default)
GYRO_SCALE = 131.0     # LSB per deg/s, at +/-250 dps range (sensor default)

def _to_signed16(high, low):
    val = (high << 8) | low
    if val >= 0x8000:
        val -= 0x10000
    return val

def init_mpu6050(i2c, addr=MPU6050_ADDR):
    # MPU6050 boots in sleep mode - clear the sleep bit to wake it
    i2c.writeto(addr, bytes([PWR_MGMT_1 , 0x00]))
    # Configure the internal hardware Digital Low Pass Filter to ~21Hz for stability
    i2c.writeto(addr, bytes([CONFIG, 0x03]))

def get_mpu6050_data(i2c, addr=MPU6050_ADDR):
    raw = i2c.readfrom_mem(addr, ACCEL_XOUT_H, 14)

    ax = _to_signed16(raw[0], raw[1]) / ACCEL_SCALE
    ay = _to_signed16(raw[2], raw[3]) / ACCEL_SCALE
    az = _to_signed16(raw[4], raw[5]) / ACCEL_SCALE

    temp_raw = _to_signed16(raw[6], raw[7])
    temp = temp_raw / 340.0 + 36.53

    gx = _to_signed16(raw[8], raw[9]) / GYRO_SCALE
    gy = _to_signed16(raw[10], raw[11]) / GYRO_SCALE
    gz = _to_signed16(raw[12], raw[13]) / GYRO_SCALE

    return {
        'accel': {'x': ax, 'y': ay, 'z': az},
        'gyro': {'x': gx, 'y': gy, 'z': gz},
        'temp': temp,
    }
