"""Check that TensorFlow sees the GPU and can compute on it.

Run:  python scripts/check_gpu.py
Exits with code 1 if no GPU is found or the computation fails, so setup scripts can stop on it.
"""

import sys
import time


def main() -> int:
    import tensorflow as tf

    print(f"TensorFlow {tf.__version__}, built with CUDA: {tf.test.is_built_with_cuda()}")
    build = tf.sysconfig.get_build_info()
    print(f"CUDA {build.get('cuda_version')}, cuDNN {build.get('cudnn_version')}")

    gpus = tf.config.list_physical_devices("GPU")
    if not gpus:
        print("No GPU visible to TensorFlow.")
        return 1
    for gpu in gpus:
        details = tf.config.experimental.get_device_details(gpu)
        print(f"GPU: {details.get('device_name', gpu.name)}, compute capability {details.get('compute_capability')}")

    # A 4096 x 4096 matrix product on the GPU and on the CPU, to show the GPU is used and faster.
    for device in ("/GPU:0", "/CPU:0"):
        with tf.device(device):
            a = tf.random.normal((4096, 4096))
            tf.linalg.matmul(a, a).numpy()  # warm-up
            start = time.perf_counter()
            result = tf.linalg.matmul(a, a)
            result.numpy()
            print(f"{device}: matmul 4096x4096 in {time.perf_counter() - start:.3f} s (ran on {result.device})")
    return 0


if __name__ == "__main__":
    sys.exit(main())
