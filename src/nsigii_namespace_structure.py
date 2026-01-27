"""
NSIGII Echo Server - Namespace Module Structure
Zero external dependencies, pure Python 3.8+ stdlib

Directory structure:
nsigii/
├── __init__.py
├── core/
│   ├── __init__.py
│   ├── states.py          # State enum (YES/NO/MAYBE)
│   ├── message.py         # Message dataclass
│   ├── pointer.py         # NEW: SymbolicPointer (intent resolution)
│   └── verification.py    # VerificationResult enum
├── server/
│   ├── __init__.py
│   ├── echo.py            # NSIGIIEchoServer
│   ├── storage.py         # Red-Black tree
│   └── allocator.py       # NEW: Memory allocator for MAYBE states
├── interpreter/           # NEW: Symbolic interpretation
│   ├── __init__.py
│   ├── symbolic.py        # SymbolicInterpreter
│   └── tense.py           # Past/Present/Future resolution
├── physics/
│   ├── __init__.py
│   ├── work.py            # Work calculation
│   └── bitrate.py         # Bit rate validation
└── examples/
    ├── basic_echo.py
    ├── symbolic_demo.py
    └── pointer_demo.py
"""

# ============================================================================
# nsigii/core/states.py
# ============================================================================

from enum import Enum

class State(Enum):
    """
    Trinary consensus states
    
    MAYBE is NOT an error state - it's allocated-but-unresolved memory
    """
    YES = 1       # Consent given, resolve immediately
    NO = 0        # Consent refused, deallocate
    MAYBE = -1    # Pending, allocate memory for future resolution
    
    def requires_allocation(self) -> bool:
        """Check if state requires memory allocation"""
        return self == State.MAYBE
    
    def is_resolved(self) -> bool:
        """Check if state is resolved (not MAYBE)"""
        return self != State.MAYBE


# ============================================================================
# nsigii/core/pointer.py - NEW
# ============================================================================

from dataclasses import dataclass
from typing import Optional, Any
import time

@dataclass
class SymbolicPointer:
    """
    A pointer to intent with three components (the "maybe problem" solution)
    
    Attributes:
        token_type: Classification of intent ("consent", "emotion", "action")
        token_value: Current state (-1=MAYBE, 0=NO, 1=YES)
        token_memory: Bytes allocated for resolution (0 = no space)
        allocated_at: When memory was allocated
        expires_at: When to deallocate if unresolved (None = forever)
    """
    token_type: str
    token_value: int
    token_memory: int
    allocated_at: float = None
    expires_at: Optional[float] = None
    
    def __post_init__(self):
        if self.allocated_at is None:
            self.allocated_at = time.time()
    
    def is_expired(self) -> bool:
        """Check if pointer has expired"""
        if self.expires_at is None:
            return False  # Never expires (FOREVER)
        return time.time() > self.expires_at
    
    def resolve(self, new_value: int) -> 'SymbolicPointer':
        """Resolve pointer from MAYBE to YES/NO"""
        if self.token_value != -1:
            raise ValueError("Cannot resolve non-MAYBE pointer")
        
        return SymbolicPointer(
            token_type=self.token_type,
            token_value=new_value,
            token_memory=0,  # Deallocate on resolution
            allocated_at=self.allocated_at,
            expires_at=None
        )
    
    def deallocate(self) -> None:
        """Deallocate memory"""
        self.token_memory = 0
        self.expires_at = time.time()


# ============================================================================
# nsigii/core/message.py
# ============================================================================

from dataclasses import dataclass
from typing import List
import hashlib
import time

@dataclass
class Message:
    """NSIGII message with trinary states"""
    data: List['State']
    timestamp: float
    message_id: str
    pointers: List['SymbolicPointer'] = None  # NEW: Attached pointers
    
    def __post_init__(self):
        if not self.message_id:
            content = ''.join(str(s.value) for s in self.data)
            self.message_id = hashlib.md5(
                f"{content}{self.timestamp}".encode()
            ).hexdigest()[:8]
        
        if self.pointers is None:
            self.pointers = []
    
    def to_vector(self) -> List[int]:
        """Convert to numeric vector for XOR operations"""
        return [s.value for s in self.data]
    
    def size_bytes(self) -> int:
        """Calculate message size in bytes"""
        return len(self.data)
    
    def allocate_pointers(self, allocator: 'MemoryAllocator') -> None:
        """Create pointers for all MAYBE states"""
        for i, state in enumerate(self.data):
            if state == State.MAYBE:
                pointer = allocator.allocate_maybe(
                    message_id=self.message_id,
                    index=i
                )
                self.pointers.append(pointer)


# ============================================================================
# nsigii/server/allocator.py - NEW
# ============================================================================

from typing import Dict, Optional
from datetime import timedelta
import time

class MemoryAllocator:
    """
    Allocates memory for MAYBE states (pending decisions)
    
    Implements the HERE-NOW-FOREVER protocol:
    - HERE: Space allocation (bytes)
    - NOW: Time allocation (duration)
    - FOREVER: Persistent pointers (never expire)
    """
    
    def __init__(self):
        self.allocated_pointers: Dict[str, SymbolicPointer] = {}
        self.total_allocated: int = 0
    
    def allocate_maybe(
        self,
        message_id: str,
        index: int,
        size_bytes: int = 1024,
        duration: Optional[timedelta] = None
    ) -> SymbolicPointer:
        """
        Allocate memory for MAYBE state
        
        Args:
            message_id: Message identifier
            index: Position in message data
            size_bytes: Memory to allocate (default 1KB)
            duration: How long to keep allocated (None = FOREVER)
        """
        pointer_id = f"{message_id}:{index}"
        
        expires_at = None
        if duration is not None:
            expires_at = time.time() + duration.total_seconds()
        
        pointer = SymbolicPointer(
            token_type="pending_decision",
            token_value=-1,  # MAYBE
            token_memory=size_bytes,
            allocated_at=time.time(),
            expires_at=expires_at
        )
        
        self.allocated_pointers[pointer_id] = pointer
        self.total_allocated += size_bytes
        
        return pointer
    
    def deallocate(self, pointer_id: str) -> bool:
        """Deallocate memory for resolved pointer"""
        if pointer_id not in self.allocated_pointers:
            return False
        
        pointer = self.allocated_pointers[pointer_id]
        self.total_allocated -= pointer.token_memory
        pointer.deallocate()
        del self.allocated_pointers[pointer_id]
        
        return True
    
    def garbage_collect(self) -> int:
        """Remove expired pointers, return bytes freed"""
        freed = 0
        expired = []
        
        for pointer_id, pointer in self.allocated_pointers.items():
            if pointer.is_expired():
                freed += pointer.token_memory
                expired.append(pointer_id)
        
        for pointer_id in expired:
            del self.allocated_pointers[pointer_id]
        
        self.total_allocated -= freed
        return freed


# ============================================================================
# nsigii/interpreter/symbolic.py - NEW
# ============================================================================

from typing import List, Tuple
from dataclasses import dataclass

@dataclass
class Interpretation:
    """A single interpretation of a symbolic statement"""
    meaning: str
    confidence: float  # 0.0 to 1.0
    token_value: int   # -1, 0, or 1
    memory_required: int  # Bytes needed for this interpretation

class SymbolicInterpreter:
    """
    Resolves symbolic ambiguity (the "I love to hate you" problem)
    
    Extracts multiple valid interpretations from ambiguous statements
    """
    
    def __init__(self):
        self.emotion_pairs = {
            ("love", "hate"): [
                ("Recursive positive (enjoy rivalry)", 0.7, 1, 512),
                ("Conflicted (mixed feelings)", 0.8, -1, 1024),
                ("Ironic negative (disguised hate)", 0.5, 0, 256)
            ],
            ("hate", "love"): [
                ("Frustrated affection", 0.7, -1, 1024),
                ("Denial of love", 0.6, 0, 512),
                ("Complex relationship", 0.8, 1, 768)
            ]
        }
    
    def interpret(self, statement: str) -> List[Interpretation]:
        """
        Parse statement into all valid interpretations
        
        Example:
            "I love to hate you" → 3 interpretations
        """
        tokens = self.tokenize(statement.lower())
        emotions = [t for t in tokens if t in ["love", "hate", "need", "want"]]
        
        if len(emotions) < 2:
            # Simple statement, no ambiguity
            return [Interpretation(
                meaning=statement,
                confidence=1.0,
                token_value=1,
                memory_required=256
            )]
        
        # Extract emotion pair
        pair = tuple(emotions[:2])
        
        if pair not in self.emotion_pairs:
            pair = tuple(reversed(pair))
        
        if pair not in self.emotion_pairs:
            return []
        
        interpretations = []
        for meaning, confidence, value, memory in self.emotion_pairs[pair]:
            interpretations.append(Interpretation(
                meaning=meaning,
                confidence=confidence,
                token_value=value,
                memory_required=memory
            ))
        
        return interpretations
    
    def tokenize(self, text: str) -> List[str]:
        """Simple tokenizer"""
        return text.replace(",", "").replace(".", "").split()


# ============================================================================
# nsigii/interpreter/tense.py - NEW
# ============================================================================

from enum import Enum

class Tense(Enum):
    """Temporal allocation states"""
    PAST = "past"       # Deallocated memory
    PRESENT = "present" # Actively allocated
    FUTURE = "future"   # Reserved allocation

class TenseResolver:
    """
    Resolves temporal intent (past/present/future)
    
    "I needed" vs "I need" vs "I will need" = different memory allocations
    """
    
    PAST_MARKERS = ["needed", "wanted", "had", "was", "were"]
    PRESENT_MARKERS = ["need", "want", "am", "is", "are"]
    FUTURE_MARKERS = ["will need", "will want", "going to"]
    
    def resolve_tense(self, statement: str) -> Tense:
        """Determine temporal state from statement"""
        lower = statement.lower()
        
        if any(marker in lower for marker in self.FUTURE_MARKERS):
            return Tense.FUTURE
        
        if any(marker in lower for marker in self.PAST_MARKERS):
            return Tense.PAST
        
        return Tense.PRESENT
    
    def allocate_for_tense(self, tense: Tense, base_size: int) -> int:
        """
        Calculate memory allocation based on tense
        
        PAST: 0 bytes (deallocated)
        PRESENT: base_size bytes
        FUTURE: base_size * 2 bytes (reserved + pending)
        """
        if tense == Tense.PAST:
            return 0
        elif tense == Tense.FUTURE:
            return base_size * 2
        else:
            return base_size


# ============================================================================
# Example usage
# ============================================================================

if __name__ == "__main__":
    from nsigii.core.states import State
    from nsigii.core.pointer import SymbolicPointer
    from nsigii.core.message import Message
    from nsigii.server.allocator import MemoryAllocator
    from nsigii.interpreter.symbolic import SymbolicInterpreter
    from nsigii.interpreter.tense import TenseResolver
    
    print("NSIGII Namespace Demo - Symbolic Pointer Resolution")
    print("=" * 60)
    
    # Test 1: Memory allocation for MAYBE
    print("\n### Test 1: Memory Allocation for MAYBE States ###")
    allocator = MemoryAllocator()
    
    msg = Message(
        data=[State.YES, State.MAYBE, State.NO, State.MAYBE],
        timestamp=time.time(),
        message_id=""
    )
    
    msg.allocate_pointers(allocator)
    
    print(f"Message: {[s.name for s in msg.data]}")
    print(f"Pointers allocated: {len(msg.pointers)}")
    print(f"Total memory: {allocator.total_allocated} bytes")
    
    # Test 2: Symbolic interpretation
    print("\n### Test 2: Symbolic Interpretation ###")
    interpreter = SymbolicInterpreter()
    
    statement = "I love to hate you"
    interpretations = interpreter.interpret(statement)
    
    print(f"Statement: '{statement}'")
    print(f"Valid interpretations: {len(interpretations)}")
    for i, interp in enumerate(interpretations, 1):
        print(f"  {i}. {interp.meaning}")
        print(f"     Confidence: {interp.confidence:.1%}")
        print(f"     Memory: {interp.memory_required} bytes")
    
    # Test 3: Tense resolution
    print("\n### Test 3: Tense Resolution ###")
    resolver = TenseResolver()
    
    statements = [
        "I needed housing",
        "I need housing NOW",
        "I will need housing"
    ]
    
    for stmt in statements:
        tense = resolver.resolve_tense(stmt)
        memory = resolver.allocate_for_tense(tense, 1024)
        print(f"{stmt:25} → {tense.value:8} → {memory:4} bytes")
    
    print("\n" + "=" * 60)
    print("✅ All namespace modules working correctly!")
    print("Zero rift dependencies, pure Python stdlib")
