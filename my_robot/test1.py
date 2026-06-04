#!/usr/bin/env python3
# -*- coding: utf-8 -*-
"""
single_motor_test_new.py

只用于测试 1 个达妙电机：
- 不修改 DM_CAN.py
- 不修改 DM_Motor_Device.py
- 不调用 ArmManager
- 不初始化 6 个电机
- 不设置零位
- 不保存参数到 Flash

运行前确认：
1. 本文件与 DM_CAN.py、DM_Motor_Device.py 放在同一目录
2. 修改 SERIAL_PORT 为你的串口，比如 COM8
3. 确认 MOTOR_ID 和 MASTER_ID 与实际电机一致
"""

import os
import sys
import time

# 让 Python 优先从当前文件目录导入 DM_CAN.py / DM_Motor_Device.py
CURRENT_DIR = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, CURRENT_DIR)

from DM_Motor_Device import MultiMotorController
from DM_CAN import DM_Motor_Type, Control_Type


# =========================
# 需要你根据实际情况修改的参数
# =========================
SERIAL_PORT = "/dev/ttyACM0"                    # Windows: "COM8"；Linux: "/dev/ttyACM0"
BAUDRATE = 921600

MOTOR_ID = 0x02                         # 要测试的电机 ID
MASTER_ID = 0x12                        # 主站 ID，通常与电机 ID 配套，比如 0x01 -> 0x11
MOTOR_TYPE = DM_Motor_Type.DM4340       # 你的电机型号

a=1.57
b=-0.7
# TEST_DELTA_RAD = 1.57                   # 测试转动幅度，第一次建议 0.10~0.20 rad
TEST_VELOCITY = 0.3                   # 测试速度，第一次建议小一点
SEND_PERIOD = 0.02                      # 发送周期，0.02s = 50Hz
MOVE_TIME = 10                         # 每个动作持续时间


def send_pos_for_time(controller, motor_id, target_pos, target_vel, duration):
    """
    持续发送位置速度控制指令。
    达妙电机通常需要周期性发送控制帧，不建议只发一次。
    """
    count = int(duration / SEND_PERIOD)
    for _ in range(count):
        controller.control_pos_vel(motor_id, target_pos, target_vel)
        time.sleep(SEND_PERIOD)


def print_status(controller, motor_id, title="电机状态"):
    """
    读取并打印电机状态。
    注意：底层状态是通过发送/刷新后更新的缓存值。
    """
    status = controller.get_motor_status(motor_id, auto_refresh=True)
    if status is None:
        print(f"{title}: 读取失败")
        return None

    print(
        f"{title}: "
        f"位置={status['position']:.4f} rad, "
        f"速度={status['velocity']:.4f} rad/s, "
        f"力矩={status['torque']:.4f} Nm"
    )
    return status


def main():
    controller = None

    print("=" * 60)
    print("单电机测试程序：只测试一个电机，不改原工程代码")
    print("=" * 60)
    print(f"串口: {SERIAL_PORT}")
    print(f"波特率: {BAUDRATE}")
    print(f"电机 ID: 0x{MOTOR_ID:02X}")
    print(f"主站 ID: 0x{MASTER_ID:02X}")
    print(f"电机型号: {MOTOR_TYPE.name}")
    print("=" * 60)

    try:
        # 1. 创建控制器
        controller = MultiMotorController(SERIAL_PORT, BAUDRATE)

        # 2. 添加一个电机
        controller.add_motor(
            motor_type=MOTOR_TYPE,
            motor_id=MOTOR_ID,
            master_id=MASTER_ID,
            motor_name="single_test_motor"
        )

        # 3. 设置为位置速度模式
        # save_to_flash=False：只临时切换，不写入电机 Flash
        print("\n[1] 设置控制模式为 POS_VEL，不保存到 Flash")
        ok = controller.setup_motor(
            MOTOR_ID,
            Control_Type.POS_VEL,
            save_to_flash=False
        )
        if not ok:
            print("控制模式设置失败，程序退出")
            return

        time.sleep(0.3)

        # 4. 使能电机
        print("\n[2] 使能电机")
        controller.enable_motor(MOTOR_ID, delay_seconds=0.5)

        # 5. 读取当前位置
        print("\n[3] 读取当前位置")
        status = print_status(controller, MOTOR_ID, "初始状态")
        if status is None:
            print("无法读取电机状态，程序退出")
            return

        start_pos = float(status["position"])
        pos_1 = start_pos + a
        pos_2 = start_pos + b

        print("\n[4] 开始小幅度测试")
        print(f"起点位置: {start_pos:.4f} rad")
        print(f"目标 1: {pos_1:.4f} rad")
        # print(f"目标 2: {pos_2:.4f} rad")
        print(f"速度: {TEST_VELOCITY:.4f} rad/s")

        input("\n确认电机周围安全后，按 Enter 开始运动测试...")

        # 动作 A：当前位置 + 小角度
        print("\n移动到目标 1")
        send_pos_for_time(controller, MOTOR_ID, pos_1, TEST_VELOCITY, MOVE_TIME)
        print_status(controller, MOTOR_ID, "目标 1 后状态")
        time.sleep(0.5)

        # 动作 B：当前位置 - 小角度
        print("\n移动到目标 2")
        send_pos_for_time(controller, MOTOR_ID, pos_2, TEST_VELOCITY, MOVE_TIME)
        print_status(controller, MOTOR_ID, "目标 2 后状态")
        time.sleep(0.5)

        # 动作 C：回到测试起点
        print("\n回到测试起点")
        send_pos_for_time(controller, MOTOR_ID, start_pos, TEST_VELOCITY, MOVE_TIME)
        print_status(controller, MOTOR_ID, "回到起点后状态")

        print("\n单电机测试完成")

    except KeyboardInterrupt:
        print("\n用户中断，准备失能电机")

    except Exception as e:
        print(f"\n程序出错: {e}")

    finally:
        # 安全退出：只失能这个电机，不强制回零
        if controller is not None:
            try:
                print("\n[退出] 失能测试电机")
                controller.disable_motor(MOTOR_ID)
                time.sleep(0.2)

                if controller.serial_device and controller.serial_device.is_open:
                    controller.serial_device.close()
                    print("[退出] 串口已关闭")
            except Exception as e:
                print(f"[退出] 关闭时出错: {e}")

        print("程序结束")


if __name__ == "__main__":
    main()
