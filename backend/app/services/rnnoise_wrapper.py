import ctypes
import os
import sys
import numpy as np
import platform

# Constants for RNNoise
FRAME_SIZE = 480  # 480 samples for 10ms at 48kHz

class RNNoiseWrapper:
    def __init__(self, lib_path=None):
        self.lib = None
        self._load_library(lib_path)
        
        if self.lib:
            # void *rnnoise_create(void *model);
            self.lib.rnnoise_create.restype = ctypes.c_void_p
            self.lib.rnnoise_create.argtypes = [ctypes.c_void_p]

            # int rnnoise_process_frame(void *st, float *out, const float *in);
            self.lib.rnnoise_process_frame.restype = ctypes.c_float
            self.lib.rnnoise_process_frame.argtypes = [
                ctypes.c_void_p,
                ctypes.POINTER(ctypes.c_float),
                ctypes.POINTER(ctypes.c_float)
            ]

            # void rnnoise_destroy(void *st);
            self.lib.rnnoise_destroy.restype = None
            self.lib.rnnoise_destroy.argtypes = [ctypes.c_void_p]
            
            print("✅ RNNoise library loaded successfully")
        else:
            print("⚠️ RNNoise library NOT loaded. Denoising will be simulated/bypassed.")

    def _load_library(self, lib_path):
        """Attempts to load the RNNoise shared library."""
        if lib_path:
            paths = [lib_path]
        else:
            # Common paths based on OS
            system = platform.system()
            if system == "Windows":
                paths = ["librnnoise.dll", "rnnoise.dll", "./librnnoise.dll"]
            elif system == "Darwin": # MacOS
                paths = ["librnnoise.dylib", "/usr/local/lib/librnnoise.dylib"]
            else: # Linux
                paths = ["librnnoise.so", "/usr/local/lib/librnnoise.so", "./librnnoise.so"]

        for path in paths:
            try:
                self.lib = ctypes.cdll.LoadLibrary(path)
                return
            except OSError:
                continue

    def create_state(self):
        """Creates a new RNNoise state instance."""
        if not self.lib:
            return None
        return self.lib.rnnoise_create(None)

    def destroy_state(self, state):
        """Frees the RNNoise state instance."""
        if self.lib and state:
            self.lib.rnnoise_destroy(state)

    def process_frame(self, state, input_frame):
        """
        Processes a single frame of audio (480 samples).
        Input: numpy array of floats (float32)
        Output: numpy array of floats (denoised)
        """
        if not self.lib or not state:
            return input_frame # Bypass if library missing

        # Ensure correct type and shape
        if len(input_frame) != FRAME_SIZE:
             # Pad or trim if necessary (though caller should handle this)
            if len(input_frame) < FRAME_SIZE:
                input_frame = np.pad(input_frame, (0, FRAME_SIZE - len(input_frame)))
            else:
                input_frame = input_frame[:FRAME_SIZE]

        in_ptr = input_frame.ctypes.data_as(ctypes.POINTER(ctypes.c_float))
        output_frame = np.zeros(FRAME_SIZE, dtype=np.float32)
        out_ptr = output_frame.ctypes.data_as(ctypes.POINTER(ctypes.c_float))

        # rnnoise_process_frame returns voice activity probability (vad_prob)
        vad_prob = self.lib.rnnoise_process_frame(state, out_ptr, in_ptr)
        
        return output_frame, vad_prob

# Singleton instance
_rnnoise_instance = None

def get_rnnoise_wrapper():
    global _rnnoise_instance
    if _rnnoise_instance is None:
        _rnnoise_instance = RNNoiseWrapper()
    return _rnnoise_instance
