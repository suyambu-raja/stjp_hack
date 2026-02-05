"""
MediaPipe Service
=================
Computer vision processing using Google MediaPipe.

Supports:
- Face Detection
- Face Mesh (landmarks)
- Hand Tracking
- Pose Estimation
"""

import io
import base64
from typing import Optional, Dict, List, Tuple, Union
from dataclasses import dataclass, field
from enum import Enum
import threading
import numpy as np

# OpenCV
try:
    import cv2
    OPENCV_AVAILABLE = True
except ImportError:
    OPENCV_AVAILABLE = False
    print("⚠️ OpenCV not available.")

# MediaPipe
try:
    import mediapipe as mp
    MEDIAPIPE_AVAILABLE = True
except ImportError:
    MEDIAPIPE_AVAILABLE = False
    print("⚠️ MediaPipe not available.")


class DetectionType(str, Enum):
    """Supported MediaPipe detection types."""
    FACE = "face"
    FACE_MESH = "face_mesh"
    HANDS = "hands"
    POSE = "pose"


@dataclass
class DetectionResult:
    """Result of MediaPipe detection."""
    detection_type: DetectionType
    detections: List[Dict]
    image_width: int
    image_height: int
    processing_time_ms: float
    success: bool = True
    error: Optional[str] = None


class MediaPipeService:
    """
    MediaPipe computer vision service.
    
    Provides face, hand, and pose detection from images.
    Solutions are loaded once and reused for efficiency.
    """
    
    _instance = None
    _lock = threading.Lock()
    
    def __new__(cls):
        if cls._instance is None:
            with cls._lock:
                if cls._instance is None:
                    cls._instance = super().__new__(cls)
                    cls._instance._initialized = False
        return cls._instance
    
    def __init__(self):
        if self._initialized:
            return
            
        self._initialized = True
        self._solutions = {}
        
        # MediaPipe solutions (lazy loaded)
        self.mp_face = None
        self.mp_face_mesh = None
        self.mp_hands = None
        self.mp_pose = None
        
        print("👁️ MediaPipe Service initialized")
    
    def _ensure_solution(self, detection_type: DetectionType) -> bool:
        """Load MediaPipe solution if not already loaded."""
        if not MEDIAPIPE_AVAILABLE:
            return False
        
        if detection_type in self._solutions:
            return True
        
        try:
            if detection_type == DetectionType.FACE:
                self.mp_face = mp.solutions.face_detection
                self._solutions[detection_type] = self.mp_face.FaceDetection(
                    model_selection=1,  # Full range model
                    min_detection_confidence=0.5
                )
                
            elif detection_type == DetectionType.FACE_MESH:
                self.mp_face_mesh = mp.solutions.face_mesh
                self._solutions[detection_type] = self.mp_face_mesh.FaceMesh(
                    static_image_mode=True,
                    max_num_faces=1,
                    refine_landmarks=True,
                    min_detection_confidence=0.5
                )
                
            elif detection_type == DetectionType.HANDS:
                self.mp_hands = mp.solutions.hands
                self._solutions[detection_type] = self.mp_hands.Hands(
                    static_image_mode=True,
                    max_num_hands=2,
                    min_detection_confidence=0.5
                )
                
            elif detection_type == DetectionType.POSE:
                self.mp_pose = mp.solutions.pose
                self._solutions[detection_type] = self.mp_pose.Pose(
                    static_image_mode=True,
                    model_complexity=1,
                    min_detection_confidence=0.5
                )
            
            print(f"✅ Loaded MediaPipe solution: {detection_type.value}")
            return True
            
        except Exception as e:
            print(f"❌ Failed to load {detection_type.value}: {e}")
            return False
    
    def decode_image(self, image_data: Union[bytes, str]) -> Optional[np.ndarray]:
        """
        Decode image from bytes or base64 string.
        
        Returns BGR numpy array (OpenCV format).
        """
        if not OPENCV_AVAILABLE:
            return None
        
        try:
            # Handle base64 string
            if isinstance(image_data, str):
                # Remove data URL prefix if present
                if "base64," in image_data:
                    image_data = image_data.split("base64,")[1]
                image_data = base64.b64decode(image_data)
            
            # Decode image
            nparr = np.frombuffer(image_data, np.uint8)
            image = cv2.imdecode(nparr, cv2.IMREAD_COLOR)
            
            return image
            
        except Exception as e:
            print(f"❌ Image decode error: {e}")
            return None
    
    def validate_image(
        self,
        image: np.ndarray,
        max_size: int = 4096,
        min_size: int = 32
    ) -> Tuple[bool, Optional[str]]:
        """Validate image dimensions."""
        if image is None:
            return False, "Invalid image data"
        
        h, w = image.shape[:2]
        
        if w < min_size or h < min_size:
            return False, f"Image too small: {w}x{h}"
        
        if w > max_size or h > max_size:
            return False, f"Image too large: {w}x{h}"
        
        return True, None
    
    def detect_faces(self, image: np.ndarray) -> DetectionResult:
        """Detect faces in image."""
        import time
        start = time.time()
        
        if not self._ensure_solution(DetectionType.FACE):
            return DetectionResult(
                detection_type=DetectionType.FACE,
                detections=[],
                image_width=image.shape[1],
                image_height=image.shape[0],
                processing_time_ms=0,
                success=False,
                error="Face detection not available"
            )
        
        try:
            # Convert BGR to RGB
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            
            # Process
            results = self._solutions[DetectionType.FACE].process(rgb_image)
            
            detections = []
            if results.detections:
                for detection in results.detections:
                    bbox = detection.location_data.relative_bounding_box
                    detections.append({
                        "confidence": detection.score[0],
                        "bounding_box": {
                            "x": bbox.xmin,
                            "y": bbox.ymin,
                            "width": bbox.width,
                            "height": bbox.height
                        }
                    })
            
            return DetectionResult(
                detection_type=DetectionType.FACE,
                detections=detections,
                image_width=image.shape[1],
                image_height=image.shape[0],
                processing_time_ms=(time.time() - start) * 1000
            )
            
        except Exception as e:
            return DetectionResult(
                detection_type=DetectionType.FACE,
                detections=[],
                image_width=image.shape[1],
                image_height=image.shape[0],
                processing_time_ms=(time.time() - start) * 1000,
                success=False,
                error=str(e)
            )
    
    def detect_face_mesh(self, image: np.ndarray) -> DetectionResult:
        """Detect face landmarks (468 points)."""
        import time
        start = time.time()
        
        if not self._ensure_solution(DetectionType.FACE_MESH):
            return DetectionResult(
                detection_type=DetectionType.FACE_MESH,
                detections=[],
                image_width=image.shape[1],
                image_height=image.shape[0],
                processing_time_ms=0,
                success=False,
                error="Face mesh not available"
            )
        
        try:
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            results = self._solutions[DetectionType.FACE_MESH].process(rgb_image)
            
            detections = []
            if results.multi_face_landmarks:
                for face_landmarks in results.multi_face_landmarks:
                    landmarks = []
                    for lm in face_landmarks.landmark:
                        landmarks.append({
                            "x": lm.x,
                            "y": lm.y,
                            "z": lm.z
                        })
                    detections.append({
                        "landmarks": landmarks,
                        "landmark_count": len(landmarks)
                    })
            
            return DetectionResult(
                detection_type=DetectionType.FACE_MESH,
                detections=detections,
                image_width=image.shape[1],
                image_height=image.shape[0],
                processing_time_ms=(time.time() - start) * 1000
            )
            
        except Exception as e:
            return DetectionResult(
                detection_type=DetectionType.FACE_MESH,
                detections=[],
                image_width=image.shape[1],
                image_height=image.shape[0],
                processing_time_ms=(time.time() - start) * 1000,
                success=False,
                error=str(e)
            )
    
    def detect_hands(self, image: np.ndarray) -> DetectionResult:
        """Detect hands and landmarks."""
        import time
        start = time.time()
        
        if not self._ensure_solution(DetectionType.HANDS):
            return DetectionResult(
                detection_type=DetectionType.HANDS,
                detections=[],
                image_width=image.shape[1],
                image_height=image.shape[0],
                processing_time_ms=0,
                success=False,
                error="Hand detection not available"
            )
        
        try:
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            results = self._solutions[DetectionType.HANDS].process(rgb_image)
            
            detections = []
            if results.multi_hand_landmarks:
                for i, hand_landmarks in enumerate(results.multi_hand_landmarks):
                    handedness = "Unknown"
                    if results.multi_handedness and i < len(results.multi_handedness):
                        handedness = results.multi_handedness[i].classification[0].label
                    
                    landmarks = []
                    for lm in hand_landmarks.landmark:
                        landmarks.append({
                            "x": lm.x,
                            "y": lm.y,
                            "z": lm.z
                        })
                    
                    detections.append({
                        "handedness": handedness,
                        "landmarks": landmarks
                    })
            
            return DetectionResult(
                detection_type=DetectionType.HANDS,
                detections=detections,
                image_width=image.shape[1],
                image_height=image.shape[0],
                processing_time_ms=(time.time() - start) * 1000
            )
            
        except Exception as e:
            return DetectionResult(
                detection_type=DetectionType.HANDS,
                detections=[],
                image_width=image.shape[1],
                image_height=image.shape[0],
                processing_time_ms=(time.time() - start) * 1000,
                success=False,
                error=str(e)
            )
    
    def detect_pose(self, image: np.ndarray) -> DetectionResult:
        """Detect body pose landmarks."""
        import time
        start = time.time()
        
        if not self._ensure_solution(DetectionType.POSE):
            return DetectionResult(
                detection_type=DetectionType.POSE,
                detections=[],
                image_width=image.shape[1],
                image_height=image.shape[0],
                processing_time_ms=0,
                success=False,
                error="Pose detection not available"
            )
        
        try:
            rgb_image = cv2.cvtColor(image, cv2.COLOR_BGR2RGB)
            results = self._solutions[DetectionType.POSE].process(rgb_image)
            
            detections = []
            if results.pose_landmarks:
                landmarks = []
                for lm in results.pose_landmarks.landmark:
                    landmarks.append({
                        "x": lm.x,
                        "y": lm.y,
                        "z": lm.z,
                        "visibility": lm.visibility
                    })
                
                detections.append({
                    "landmarks": landmarks,
                    "landmark_count": len(landmarks)
                })
            
            return DetectionResult(
                detection_type=DetectionType.POSE,
                detections=detections,
                image_width=image.shape[1],
                image_height=image.shape[0],
                processing_time_ms=(time.time() - start) * 1000
            )
            
        except Exception as e:
            return DetectionResult(
                detection_type=DetectionType.POSE,
                detections=[],
                image_width=image.shape[1],
                image_height=image.shape[0],
                processing_time_ms=(time.time() - start) * 1000,
                success=False,
                error=str(e)
            )
    
    def analyze(
        self,
        image_data: Union[bytes, str, np.ndarray],
        detection_type: DetectionType = DetectionType.FACE
    ) -> DetectionResult:
        """
        Analyze image with specified detection type.
        
        Args:
            image_data: Image as bytes, base64 string, or numpy array
            detection_type: Type of detection to perform
            
        Returns:
            DetectionResult with detections
        """
        # Decode if needed
        if isinstance(image_data, (bytes, str)):
            image = self.decode_image(image_data)
        else:
            image = image_data
        
        if image is None:
            return DetectionResult(
                detection_type=detection_type,
                detections=[],
                image_width=0,
                image_height=0,
                processing_time_ms=0,
                success=False,
                error="Failed to decode image"
            )
        
        # Validate
        valid, error = self.validate_image(image)
        if not valid:
            return DetectionResult(
                detection_type=detection_type,
                detections=[],
                image_width=image.shape[1] if image is not None else 0,
                image_height=image.shape[0] if image is not None else 0,
                processing_time_ms=0,
                success=False,
                error=error
            )
        
        # Route to appropriate detector
        if detection_type == DetectionType.FACE:
            return self.detect_faces(image)
        elif detection_type == DetectionType.FACE_MESH:
            return self.detect_face_mesh(image)
        elif detection_type == DetectionType.HANDS:
            return self.detect_hands(image)
        elif detection_type == DetectionType.POSE:
            return self.detect_pose(image)
        else:
            return DetectionResult(
                detection_type=detection_type,
                detections=[],
                image_width=image.shape[1],
                image_height=image.shape[0],
                processing_time_ms=0,
                success=False,
                error=f"Unknown detection type: {detection_type}"
            )


# Singleton accessor
_mediapipe_service: Optional[MediaPipeService] = None


def get_mediapipe_service() -> MediaPipeService:
    """Get the singleton MediaPipe service."""
    global _mediapipe_service
    if _mediapipe_service is None:
        _mediapipe_service = MediaPipeService()
    return _mediapipe_service
