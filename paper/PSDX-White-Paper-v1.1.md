# PSDX: An Encrypted Directory Snapshot Format

Pasadhi Project · Technical White Paper v1.1 · 5 December 2026
Implementation baseline: Pasadhi v0.2.24, Vault framing v1, directory payload v1

**Abstract.** PSDX stores a directory tree as a sequential encrypted archive. It combines ML-KEM-768 key encapsulation, HKDF-SHA-256 key derivation, and independently authenticated AES-256-GCM records. The encrypted payload contains paths, entry types, lengths, and file contents. The reader stages plaintext and publishes the restored directory only after validating the complete stream. This paper describes the binary format, the encode/decode procedure, verification evidence, and limits of the current prototype. Revision 1.1 adds system and stream diagrams and records separately the paper, application, and format versions.

**Index terms:** authenticated encryption, ML-KEM, archive format, directory snapshot, post-quantum cryptography.

## I. Scope and threat model

A PSDX directory archive protects data at rest against an observer with a copy of the archive and an attacker who alters its bytes. The recipient must obtain the correct public key through a trusted channel before packing. The private key, source filesystem, restore host, and destination parent are trusted. An attacker with the private key can decrypt existing captures. At-rest properties are independent of the Pasadhi network envelope.

The reference implementation is the basis for this specification [5]. See Appendix A for system boundaries, record layout and the encryption/decryption flow. The archive exposes its format marker, ciphertext size and record boundaries. With the canonical writer’s framing, the sum of public record lengths reveals the exact serialized plaintext length. Entry names and per-file lengths are encrypted, though external knowledge of the tree can still support inference. There is no padding or compression.

## II. Outer binary format

All integers are unsigned and big-endian. Concatenation is denoted by “||”. Offsets are measured from zero.

- Header H: bytes 0–13 contain ASCII PASADHI-VAULT followed by 0x01. Bytes 14–1101 contain the 1,088-byte ML-KEM-768 ciphertext. The first record begins at offset 1102.
- Record: uint32 n || nonce (12 bytes) || GCM ciphertext (n bytes) || GCM tag (16 bytes). A complete record occupies 32 + n bytes.
- Data: 1 ≤ n ≤ 1,048,576. The canonical writer fills blocks to 1 MiB except for the final data block. The reader accepts shorter intermediate blocks.
- End: a record with n = 0 authenticates the end of the stream. Exact input EOF follows its tag. At most 2^32 records are accepted, including this marker.

## III. Cryptographic construction

Generate a recipient ML-KEM-768 key pair [1]. The reference implementation reads a raw 1,184-byte encapsulation key from .public and a raw 64-byte Go ML-KEM seed from .private. No PEM headers or newline are used. The seed reconstructs the decapsulation key. Key files and archives are separate objects.

For each archive, run ML-KEM-768 Encaps with the recipient public key to obtain shared secret S and encapsulation ciphertext C. Set H to the format marker followed by C. Derive 32 bytes via HKDF-SHA-256 [2], with S as input keying material, absent salt, and the exact ASCII info string below. The opening side runs Decaps with C and derives the same key.

    PASADHI vault v1 AES-256-GCM

For zero-based record index i, compute the additional authenticated data below. Encrypt or authenticate with AES-256-GCM [3] using a newly sampled 96-bit random nonce per record and a 128-bit tag. The nonce is stored before the ciphertext.

    AAD = SHA-256(H) || uint64(i) || uint32(n)

The header hash and record index associate a record with its archive and position. The declared length participates in authentication. Go’s random-nonce GCM API limits encryption to 2^32 messages per key [4]. Fresh encapsulation provides an independent derived key for each normally generated archive. The decoder validates framing and authenticates every record, including the empty terminal record.

## IV. Encrypted directory stream

The plaintext starts with ASCII PSDX-DIRECTORY followed by 0x01 (15 bytes total). Each subsequent entry begins with an 11-byte header and is immediately followed by the path bytes and, for files, the content bytes.

- Type 0x01: directory. The header is type || uint16 path length || uint64 size. Size must be zero. No content follows the path.
- Type 0x02: regular file. The same header carries the content byte count, from zero through 2^63−1. Exactly that many bytes follow its path.
- Type 0x00: end of directory stream. This is a single byte. Exact plaintext EOF follows it.

The root is implicit. Parents precede their children. The implementation accepts up to 1,000,000 entries and 4,096 bytes per nonempty UTF-8 path. Paths are relative, use slash separators and exclude dot components, backslashes, colons, NUL bytes and components ending in a space or period. Target OS rules apply, including collisions under case-insensitive path comparison.

## V. Encoding and restoration

**Pack.** Walk the directory in lexical traversal order, handling regular files and directories. Reject unsupported entry types, including symbolic links discovered in traversal. Stream headers, paths and file data through the outer encoder. The writer checks file identity before copying and rechecks size and modification time afterward. The source should be quiescent for consistency across files. Write ciphertext to a temporary file in the destination parent, sync it, then publish with a hard link that fails if the destination exists. This requires hard-link support on the destination filesystem.

**Unpack.** Read the outer header and derive the AES key. Authenticate each record, then feed its plaintext into the directory parser. Resolve paths under a fresh staging root via Go’s os.Root, create files exclusively and require parent directories in order. An inner marker is accepted only when the authenticated outer stream reaches its own terminator and physical EOF. On success, close the staging root and rename it into place. Failure triggers best-effort removal of the staging directory.

**Compatibility.** The outer framing is shared with the single-file Vault operation. Directory detection requires the authenticated inner marker. The format is sequential and has no random-access index. It omits permissions, timestamps, ownership, extended attributes and link semantics.

## VI. Verification evidence

The reference test suite [5] exercises a multi-record directory round trip, checks that selected path and content strings are absent as literals in the stored file, confirms rejection of an existing restore destination, and checks that a truncated final record leaves no published destination. A Windows WebView2 integration check in the v0.2.24 build exercised key creation, packing and restoration through Settings. These results indicate functional behavior under the tested conditions. Independent interoperability vectors, a formal proof and a performance benchmark are outside the evidence for this revision.

## VII. Security limits and deployment

**Origin and freshness.** Any holder of the public key can create a valid container. Record authentication detects alterations to a particular archive, while sender attribution and initial archive selection require an external trusted signature or channel. Replay of an older valid archive is possible. There is no forward secrecy against later compromise of the recipient private key.

**Restore boundary.** Staged plaintext exists before final authentication and may persist after a crash. Use a protected destination parent on an encrypted filesystem when plaintext residue matters. The final existence check and rename are separate operations. Concurrent writers to the destination parent can race that check, with behavior depending on the OS. Atomic publication and crash durability have different guarantees.

**Resource limits.** The format limits record size, record count and entry count. A valid archive can still consume substantial disk space or runtime. Impose quotas and time limits at the deployment boundary. Portable naming remains subject to case folding, Unicode handling and target filesystem restrictions.

**Operational maturity.** PSDX is a snapshot container prototype. Mounted read/write operation, journaling, key rotation, multi-recipient access, and rollback detection would require additional design. The use of standardized primitives provides no independent certification of the implementation or composition.

## VIII. Conclusion

PSDX v1 offers a documented binary format for sequential encrypted directory snapshots. Its two-level framing binds each record to a header and position, and makes successful restoration contingent on an authenticated end of stream. This specification supports implementation review and future cross-platform conformance work.

## References

[1] NIST, FIPS 203, Module-Lattice-Based Key-Encapsulation Mechanism Standard, 2024. https://doi.org/10.6028/NIST.FIPS.203

[2] H. Krawczyk and P. Eronen, RFC 5869, HMAC-based Extract-and-Expand Key Derivation Function (HKDF), 2010. https://www.rfc-editor.org/rfc/rfc5869

[3] M. Dworkin, NIST SP 800-38D, Recommendation for Block Cipher Modes of Operation: GCM and GMAC, 2007. https://doi.org/10.6028/NIST.SP.800-38D

[4] Go Authors, crypto/cipher, NewGCMWithRandomNonce. https://pkg.go.dev/crypto/cipher#NewGCMWithRandomNonce

[5] Pasadhi Project, v0.2.24 implementation, transport/pqc/vault.go, directory_vault.go and directory_vault_test.go. https://github.com/camponggogo/pasadhi/tree/v0.2.24/transport/pqc

## Appendix A. System diagrams and version control

![PSDX system structure showing the packer, stored archive, unpacker, and separate recipient keys](figures/psdx-v1.1-system.svg)

**Fig. 1. System structure.** The archive can pass through untrusted storage. The public key is supplied to the packer, and the private key is supplied separately to the unpacker. Restore stages plaintext under a confined root and publishes it only after both stream endings validate.

![PSDX outer header, encrypted records and inner directory sequence](figures/psdx-v1.1-layout.svg)

**Fig. 2. Container layout.** The public header and record framing carry the encrypted inner stream. A record boundary can split an entry header, name or file body. The two end markers belong to different layers and both are required for directory restore.

![PSDX data stream from serialization through encryption and from authentication through restoration](figures/psdx-v1.1-stream.svg)

**Fig. 3. Encryption and restore flow.** ML-KEM and HKDF derive one AES key per archive. The 12-byte random nonce and authenticated record position serve distinct roles. GCM verifies each record before its plaintext reaches the parser. Any failure prevents publication at the requested restore path.

### Version control

| Version | Scope | Compatibility |
|---|---|---|
| White paper v1.0 | Initial public binary-format description and prototype verification notes | Documents Pasadhi v0.2.24, Vault v1 and directory v1 |
| White paper v1.1 | Illustrates system structure, framing and streaming flow. Adds this revision history | Same implementation and on-disk format as v1.0 |
| Vault v1 / directory v1 | Independent outer and inner markers both ending in byte 0x01 | Current readers enforce both markers for directory restores |

The white paper version labels the document only. The Pasadhi release tag identifies the reference code. A future incompatible framing or payload revision needs its own format marker, test vectors and an explicit reader compatibility policy. The current reader rejects unknown markers at the corresponding layer.
