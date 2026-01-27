# NSIGII Echo Server

**N**ow **S**tate **I**somorphic **G**lossary **I**nterface - A trinary consensus protocol with physics-based verification

[![License: MIT](https://img.shields.io/badge/License-MIT-yellow.svg)](https://opensource.org/licenses/MIT)
[![Python 3.8+](https://img.shields.io/badge/python-3.8+-blue.svg)](https://www.python.org/downloads/)
[![Status: Proof of Concept](https://img.shields.io/badge/status-proof--of--concept-orange.svg)]()

---

## What is NSIGII?

NSIGII (pronounced "en-sig-ee") is a **here-now-forever consensus protocol** that treats **MAYBE** as a first-class state alongside YES and NO.

Unlike binary protocols that force decisions or interpret silence as consent, NSIGII:
- ✅ Preserves **MAYBE** states across network failures
- ✅ Prevents **ghosting** via mandatory echo verification  
- ✅ Uses **physics** (work calculation) to detect tampering
- ✅ Enforces **conjugate pair symmetry** for mutual understanding

---

## The Problem

```python
# Traditional binary protocol
response = input("Do you consent? (y/n): ")
if response != 'y':
    raise AccessDenied()  # Your silence = rejection
```

**Issues:**
- No way to express uncertainty
- Silence is interpreted arbitrarily  
- No verification that your intent was understood
- Ghosting is structurally enabled

---

## The NSIGII Solution

```python
# NSIGII trinary protocol
from nsigii import State, NSIGIIEchoServer

server = NSIGIIEchoServer()

message = Message(data=[State.YES, State.MAYBE, State.NO])
result, echo = server.send_with_echo(message)

if result == VerificationResult.VERIFIED:
    print("✓ Consensus achieved with MAYBE preservation")
```

**Benefits:**
- **Trinary states**: YES (1), NO (0), MAYBE (-1/θ)
- **Echo verification**: Server reflects your intent before committing
- **Isomorphic transformation**: Conjugate pairs prove mutual understanding
- **Physics-based bounds**: Work calculation (16.24J) + bit rate (0.25-5 MB/s)
- **Red-Black tree storage**: BLACK = verified consensus, RED = pending

---

## Installation

### Prerequisites
- Python 3.8+
- No external dependencies (stdlib only!)

### Quick Start

```bash
# Clone the repository
git clone https://github.com/obinexus/nsigii_echoserver.git
cd nsigii_echoserver

# Run the proof-of-concept demo
python nsigii_echo_poc.py
```

Expected output:
```
NSIGII Echo Server - Proof of Concept Demo
============================================================

### Test Case 1: YES/NO Message ###
[CLIENT] Sending: ['YES', 'NO', 'YES', 'NO']
[ECHO SERVER] Echo: ['NO', 'YES', 'NO', 'YES']
[VERIFICATION] ✓ Conjugate pair verified
Result: VERIFIED

Total messages processed: 4
Verified: 4/4
✅ All tests passed!
```

---

## Core Concepts

### 1. Trinary State System

```python
class State(Enum):
    YES = 1       # Consent given
    NO = 0        # Consent refused  
    MAYBE = -1    # Undecided (preserved, not an error)
```

### 2. Isomorphic Transformation

The echo server applies **conjugate pair mapping**:

```python
Sent:     [YES,  NO,  MAYBE]
Echo:     [NO,   YES, MAYBE]
          └──┬──┘
        Conjugate pairs verify mutual understanding
```

**Rules:**
- `My YES = Your NO`
- `My NO = Your YES`  
- `My MAYBE = Our MAYBE` (sacred, never flipped)

### 3. Physics-Based Verification

```python
# Work calculation (spring model)
Work = Force × Distance × cos(θ)
     = 1.25N × 15m × 0.866
     ≈ 16.24 Joules

# Bit rate bounds
0.25 MB/s ≤ echo_bit_rate ≤ 5.0 MB/s
```

If echo falls outside bounds → `CORRUPTED` (possible tampering)

### 4. Red-Black Tree Consensus Storage

```python
if verification == VERIFIED:
    tree.insert(echo, color=BLACK)  # Permanent consensus
else:
    tree.insert(echo, color=RED)    # Temporary/pending
```

---

## API Reference

### `NSIGIIEchoServer`

```python
class NSIGIIEchoServer:
    def __init__(self, max_timeout: float = 5.0)
    
    def send_with_echo(self, message: Message) -> Tuple[VerificationResult, EchoResponse]
    """
    Complete send → echo → verify cycle
    
    Returns:
        (VerificationResult, EchoResponse)
        - VERIFIED: Consensus achieved
        - FAILED: Echo mismatch
        - CORRUPTED: Physics bounds violated
    """
```

### `Message`

```python
@dataclass
class Message:
    data: List[State]          # Trinary states
    timestamp: float           # Unix timestamp
    message_id: str            # Unique identifier
    
    def to_vector(self) -> List[int]
    def size_bytes(self) -> int
```

### `VerificationResult`

```python
class VerificationResult(Enum):
    VERIFIED = "VERIFIED"      # Echo matches, physics OK
    FAILED = "FAILED"          # Conjugate pair mismatch
    PENDING = "PENDING"        # Awaiting confirmation
    TIMEOUT = "TIMEOUT"        # Exceeded max_timeout
    CORRUPTED = "CORRUPTED"    # Physics bounds violated
```

---

## Usage Examples

### Basic Message Exchange

```python
from nsigii import State, Message, NSIGIIEchoServer

server = NSIGIIEchoServer()

# Create message with MAYBE state
msg = Message(
    data=[State.YES, State.MAYBE, State.NO],
    timestamp=time.time(),
    message_id=""
)

# Send and verify
result, echo = server.send_with_echo(msg)

if result == VerificationResult.VERIFIED:
    print("✓ Consensus achieved")
    print(f"Echo preserved MAYBE: {State.MAYBE in echo.echo_data}")
```

### Consensus Workflow

```python
# Banking wire transfer approval
approval = Message(data=[State.MAYBE])  # User unsure

result, _ = server.send_with_echo(approval)

if result == VerificationResult.VERIFIED:
    # MAYBE state preserved, no forced decision
    schedule_followup_in_24h()
else:
    # Echo failed, reject transaction
    reject_with_reason("Consensus not achieved")
```

### Network Communication (Future)

```python
# Client-server model (planned)
from nsigii.network import NSIGIIClient, NSIGIIServer

# Server
server = NSIGIIServer(host="0.0.0.0", port=8080)
server.start()

# Client
client = NSIGIIClient(server_url="http://localhost:8080")
result = client.send_with_echo(message)
```

---

## Architecture

```
┌─────────────────────────────────────────────┐
│  Client (Message Sender)                     │
│  - Creates Message with trinary states       │
│  - Encodes as sparse matrix                  │
└─────────────┬───────────────────────────────┘
              │ send(encoded_message)
              ↓
┌─────────────────────────────────────────────┐
│  NSIGII Echo Server                          │
│  1. Decode message                           │
│  2. Apply isomorphic transformation          │
│     (YES↔NO, MAYBE preserved)                │
│  3. Calculate work done (16.24J)             │
│  4. Check bit rate (0.25-5 MB/s)             │
│  5. Echo back transformed message            │
└─────────────┬───────────────────────────────┘
              │ echo(transformed_message)
              ↓
┌─────────────────────────────────────────────┐
│  Verification Layer                          │
│  - XOR check (sent ⊕ echo = ε)               │
│  - Conjugate pair validation                 │
│  - MAYBE preservation check                  │
│  - Physics bounds validation                 │
└─────────────┬───────────────────────────────┘
              │ store(result)
              ↓
┌─────────────────────────────────────────────┐
│  Red-Black Tree Storage                      │
│  - BLACK nodes = verified consensus          │
│  - RED nodes = pending/failed                │
│  - BFS traversal for lookup                  │
└─────────────────────────────────────────────┘
```

---

## Mathematical Foundation

### Conjugate Pair Theorem

**For messages M and echo E:**

```
M = [m₁, m₂, ..., mₙ] where mᵢ ∈ {0, 1, θ}
E = [e₁, e₂, ..., eₙ]

Verified ⟺ ∀i: (mᵢ, eᵢ) ∈ {(0,1), (1,0), (θ,θ)}
```

**Proof sketch**: By XOR preservation and isomorphic symmetry, any echo E satisfying `M ⊕ E = ε` guarantees consensus was achieved.

### Work Verification

```
W = F · d · cos(θ)

where:
  F = 1.25 N (force constant)
  d = 15 m (message distance)
  θ = 30° (polar angle)
  
∴ W ≈ 16.24 J per message
```

### Bit Rate Bounds

```
BitRate = MessageSize / TransmissionTime

Valid range: [0.25, 5.0] MB/s

Outside range → CORRUPTED
```

---

## Integration with OBINexus

NSIGII is part of the **OBINexus** framework:

```
OBINexus Legal Policy (#NoGhosting)
          ↓
    NSIGII Protocol (Consensus)
          ↓
    riftlang Compiler (Token Verification)
          ↓
    MUKO Holographic (Dream Forensics)
```

### Planned Integrations

1. **riftlang compiler**: Token permission verification during compilation
2. **MUKO holographic system**: Dream state → consensus mapping
3. **OpenSense framework**: 8×8 human rights enforcement
4. **nlink/polybuild**: Build-time echo verification

---

## Roadmap

- [x] Proof-of-concept (Python)
- [x] Trinary state system  
- [x] Echo verification
- [x] Physics-based bounds
- [x] Red-Black tree storage
- [ ] Network layer (TCP/UDP)
- [ ] gRPC service
- [ ] riftlang integration
- [ ] MUKO bridge
- [ ] WebAssembly port
- [ ] Formal TLA+ specification

---

## Contributing

We welcome contributions! Please:

1. Fork the repository
2. Create a feature branch (`git checkout -b feature/amazing-feature`)
3. Commit your changes (`git commit -m 'Add amazing feature'`)
4. Push to the branch (`git push origin feature/amazing-feature`)
5. Open a Pull Request

### Development Setup

```bash
# Clone repo
git clone https://github.com/obinexus/nsigii_echoserver.git
cd nsigii_echoserver

# Run tests
python -m pytest tests/

# Run demo
python nsigii_echo_poc.py
```

---

## Testing

```bash
# Run all tests
python nsigii_echo_poc.py

# Expected: 4/4 tests pass
✅ Test 1: YES/NO alternating - VERIFIED
✅ Test 2: Mixed with MAYBE - VERIFIED  
✅ Test 3: All MAYBE states - VERIFIED
✅ Test 4: Complex pattern - VERIFIED
```

---

## License

MIT License - see [LICENSE](LICENSE) for details

---

## Citation

If you use NSIGII in research, please cite:

```bibtex
@software{nsigii2026,
  title={NSIGII: A Trinary Consensus Protocol with Physics-Based Verification},
  author={Okpala, Nnamdi Michael},
  year={2026},
  url={https://github.com/obinexus/nsigii_echoserver},
  note={OBINexus Project}
}
```

---

## Contact

**Nnamdi Michael Okpala**  
- GitHub: [@obinexus](https://github.com/obinexus)
- Project: [OBINexus](https://github.com/obinexus)
- Email: [Contact via GitHub]

---

## Acknowledgments

- Inspired by quantum state preservation and spring physics
- Built on Unix daemon principles (double-fork immortality)
- Part of the OBINexus #NoGhosting initiative

---

## FAQ

**Q: Why "NSIGII"?**  
A: **N**ow **S**tate **I**somorphic **G**lossary **I**nterface - it's a protocol for the "here and now" that preserves state isomorphically.

**Q: Why -1 for MAYBE instead of 2?**  
A: Theta (θ) in physics represents an unknown angle. -1 creates algebraic symmetry with XOR operations while remaining distinct from 0/1.

**Q: Is this production-ready?**  
A: Currently proof-of-concept. Network layer and formal verification coming Q2 2026.

**Q: How does this prevent ghosting?**  
A: The echo **must** acknowledge your state. If the server doesn't echo, the transaction fails. Your MAYBE persists until **you** change it.

**Q: What about Byzantine fault tolerance?**  
A: Phase 2 will add cryptographic signatures and Merkle tree verification. Current PoC assumes honest-but-curious adversary model.

---

*Built with ❤️ and physics by the OBINexus team*

*"If your protocol can't handle 'maybe,' it can't handle humans."*
