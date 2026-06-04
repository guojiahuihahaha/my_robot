#!/usr/bin/env python3
# -*- coding: utf-8 -*-

import os
import sys
import time

# 保证能导入当前目录下的 DM_CAN.py 和 DM_Motor_Device.py
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, CURRENT_DIR)

from DM_Motor_Device import MultiMotorController
from DM_CAN import DM_Motor_Type


def main():
    # =========================
    # 参数配置
    # =========================
    SERIAL_PORT = "/dev/ttyACM0"       # Linux 串口
    BAUDRATE = 921600

    MOTOR_ID = 0x02                    # 要读取的电机 ID
    MASTER_ID = 0x12                   # 0x01 对应主站 ID 一般是 0x11
    MOTOR_TYPE = DM_Motor_Type.DM4340  # 电机型号

    controller = None

    try:
        print("正在打开串口...")
        controller = MultiMotorController(SERIAL_PORT, BAUDRATE)

        print("正在添加 0x01 电机...")
        controller.add_motor(
            motor_type=MOTOR_TYPE,
            motor_id=MOTOR_ID,
            master_id=MASTER_ID,
            motor_name="motor_0x01"
        )

        time.sleep(0.2)

        print("正在读取电机当前位置...")

        # auto_refresh=True 会主动刷新一次电机状态
        status = controller.get_motor_status(MOTOR_ID, auto_refresh=True)

        if status is None:
            print("读取失败：没有获取到电机状态")
            return

        position = status["position"]
        velocity = status["velocity"]
        torque = status["torque"]

        print("=" * 50)
        print(f"电机 ID: 0x{MOTOR_ID:02X}")
        print(f"当前位置: {position:.6f} rad")
        print(f"当前速度: {velocity:.6f} rad/s")
        print(f"当前力矩: {torque:.6f} Nm")
        print("=" * 50)

    except Exception as e:
        print(f"程序出错: {e}")

    finally:
        if controller is not None:
            try:
                if controller.serial_device and controller.serial_device.is_open:
                    controller.serial_device.close()
                    print("串口已关闭")
            except Exception as e:
                print(f"关闭串口时出错: {e}")


if __name__ == "__main__":
    main()
