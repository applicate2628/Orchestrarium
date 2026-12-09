# Native copy caller admission

The producing lifecycle owner supplies the authority. The native copy library owns only its copy, readback and recovery effects. A cleanup classification, a path, an existing journal, a claimed private flag, matching contents, and an existing directory owned by the current account are not authority to start a new operation. Neither a verified copy nor an error permits source retirement.

## Existing boundary

The cleanup coordinator is read-only. General artifact disposition belongs to the producing lifecycle owner; repository inventory, custody and restoration belong to the separate manual repository-transfer owner. The publication matcher has a scanner-only wire protocol. None of these observations admits a generic command which accepts source and destination paths. The native operations package exposes no standalone copy dispatcher. The optional stock Windows distribution module provides one in-process, fresh retained-release attempt. It does not make the library callable by arbitrary paths.

**Rejected use case:** a caller has only a cleanup row naming a supposedly disposable pre-existing directory and a chosen trash path. Even if both paths open as ordinary NTFS directories, it has no current producing-owner admission, held source generation or provisioned receiver/journal. Do not start the copy, invoke the scanner, or fall back to another transfer mechanism in this case. A separate lifecycle action may verify and settle that artifact under its existing contract.

## Minimal receiving contract

- A legitimate producing owner provisions the source artifact and its operation-private receiver and journal, or reopens the same independently admitted generations through its own protected context. The caller must gain authority independently of the copy journal and of any file contents. The same owner then passes live bound directory objects and the authorized destination leaf to `copy_private_tree`; the copy code verifies all operation identities again.
- Stock retention creates its own private preparation scope, receiver, and journal under already verified parent generations. Its opaque live attempt binds the current thread, the fixed staged bundle leaf, and the independently verified full release inventory. There is no raw source-path argument, arbitrary callback, or public restart entry. Source bytes are compared again from the handles the copier actually uses before its journal starts. A command reference is not authority to adopt an existing generation.
- Return the library's distinction unchanged: observed copy with source retained, already verified copy with source retained, or explicit refusal. If the destination may already exist after a rename or receipt failure, report that state and resume only the same bound operation. Do not report fresh success from destination presence, invent a deletion receipt, or automatically retire any artifact.

## Executable caller fixture

The opt-in test takes two operator-selected disposable parent anchors, not source or destination arguments. The test producer creates new child directories directly relative to retained parent handles. Exclusive native creation supplies each first directory handle; the fixture reads back a protected access-control list with one allow entry for the current process's user and the expected owner. It then verifies that the standard directory binding holds that same identity. A private but pre-existing synthetic lookalike is refused by exclusive creation, without effect.

The test calls the existing Rust library for ordinary copy and for real rename with an injected receipt-write error. It observes unchanged source identity and bytes, recognizes the published copy under the same authority, and verifies that replay does not change the journal or receiver generation. This does not claim installed caller admission, hostile same-account isolation, arbitrary ACL or metadata preservation, or reboot/power-loss durability. The native two-process interruption scenarios were separately qualified at the underlying copy boundary.

References: [Windows object attributes and root-relative creation](https://learn.microsoft.com/en-us/windows/win32/api/ntdef/ns-ntdef-_object_attributes), [native exclusive create semantics](https://learn.microsoft.com/en-us/windows-hardware/drivers/ddi/wdm/nf-wdm-zwcreatefile), [security descriptor readback](https://learn.microsoft.com/en-us/windows/win32/api/aclapi/nf-aclapi-getsecurityinfo).
