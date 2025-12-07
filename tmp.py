import torch
import time

def occupy_gpu_memory(target_gb, device_id=0):
    """
    占用指定大小的GPU显存
    :param target_gb: 目标占用显存（GB）
    :param device_id: GPU卡号（多卡时可指定，默认0）
    """
    # 检查GPU是否可用
    if not torch.cuda.is_available():
        print("错误：未检测到可用的NVIDIA GPU，或CUDA未配置成功")
        return
    
    device = torch.device(f"cuda:{device_id}")
    print(f"使用GPU: {torch.cuda.get_device_name(device)}")
    
    # 计算目标字节数（1GB = 1024^3 字节，torch默认使用float32，每个元素4字节）
    target_bytes = target_gb * (1024 ** 3)
    element_count = int(target_bytes / 4)  # float32 每个元素4字节
    
    # 申请连续显存（用empty比zeros更快，不写入实际数据，仅占用显存）
    try:
        dummy_tensor = torch.empty((element_count,), dtype=torch.float32, device=device)
        print(f"成功占用 {target_gb}GB 显存")
        
        # 持续占用（按Ctrl+C退出）
        while True:
            time.sleep(1)
            # 定期打印显存使用情况
            used_mem = torch.cuda.memory_allocated(device) / (1024 ** 3)
            print(f"\r当前占用显存: {used_mem:.2f}GB（持续占用中，按Ctrl+C退出）", end="")
    
    except Exception as e:
        print(f"失败：{e}")
        print(f"可能原因：显存不足（目标{target_gb}GB，实际可用显存可能更少）")
    
    finally:
        # 退出时释放显存（即使报错也会执行）
        torch.cuda.empty_cache()
        print("\n已释放显存")

if __name__ == "__main__":
    # 目标占用40GB显存，可根据需要调整（比如38GB避免溢出）
    occupy_gpu_memory(target_gb=30, device_id=0)