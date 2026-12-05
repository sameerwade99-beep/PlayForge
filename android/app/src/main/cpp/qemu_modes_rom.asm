; Fixed isolated x86 diagnostic ROM. No disk, network or external guest input.
bits 16
org 0
%define ROM_BASE 0xf0000
start:
    cli
    cld
    mov ax, cs
    mov ds, ax
    mov ax, 6
    mov bx, 7
    mul bx
    cmp ax, 42
    jne fail16
    mov si, msg16
    mov dx, 0xe9
.print:
    lodsb
    test al, al
    jz enter32
    out dx, al
    jmp .print
fail16:
    mov dx, 0xf4
    mov al, 1
    out dx, al
    jmp $
enter32:
    lgdt [gdtr]
    mov eax, cr0
    or eax, 1
    mov cr0, eax
    jmp dword 0x08:(ROM_BASE + protected32)

bits 32
protected32:
    mov ax, 0x10
    mov ds, ax
    mov es, ax
    mov ss, ax
    mov esp, 0x8000
    mov eax, 0x10006
    mov ebx, 7
    mul ebx
    cmp eax, 0x7002a
    jne fail32
    test edx, edx
    jnz fail32
    ; Fixed scratch RAM, preserved across the transition to long mode.
    mov dword [0x6000], 0x11223344
    mov dword [0x6004], 0x55667788
    cmp dword [0x6000], 0x11223344
    jne fail32
    cmp dword [0x6004], 0x55667788
    jne fail32
    mov esi, ROM_BASE + msg32
    mov dx, 0xe9
.print:
    lodsb
    test al, al
    jz enter64
    out dx, al
    jmp .print
fail32:
    mov dx, 0xf4
    mov al, 2
    out dx, al
    jmp $
enter64:
    ; Guest RAM only: identity map the first 2 MiB and alias it at 2 MiB.
    xor eax, eax
    mov edi, 0x1000
    mov ecx, 4096
    rep stosd
    mov dword [0x1000], 0x2003
    mov dword [0x2000], 0x3003
    mov dword [0x3000], 0x0083
    mov dword [0x3008], 0x0083
    ; Separate 4 KiB mappings for fixed, non-contiguous guest RAM pages.
    mov dword [0x3010], 0x4003
    mov dword [0x4000], 0x9003
    mov dword [0x4008], 0xb003
    mov dword [0x4010], 0xd003
    mov dword [0x4018], 0x11003
    mov eax, cr4
    or eax, 1 << 5
    mov cr4, eax
    mov eax, 0x1000
    mov cr3, eax
    mov ecx, 0xc0000080
    rdmsr
    or eax, 1 << 8
    wrmsr
    mov eax, cr0
    or eax, 1 << 31
    mov cr0, eax
    jmp 0x18:(ROM_BASE + long64)

bits 64
long64:
    mov ax, 0x10
    mov ds, ax
    mov es, ax
    mov ss, ax
    mov rsp, 0x8000
    mov rax, 0x100000006
    mov ebx, 7
    mul rbx
    mov rcx, 0x70000002a
    cmp rax, rcx
    jne fail64
    test rdx, rdx
    jnz fail64
    ; Verify preserved data and bidirectional writes through the guest alias.
    mov rax, 0x5566778811223344
    cmp qword [0x6000], rax
    jne fail64
    cmp qword [0x206000], rax
    jne fail64
    mov rax, 0x89abcdef01234567
    mov qword [0x206000], rax
    cmp qword [0x6000], rax
    jne fail64
    mov rax, 0xfedcba9876543210
    mov qword [0x6000], rax
    cmp qword [0x206000], rax
    jne fail64
    mov qword [0x6000], 0
    cmp qword [0x206000], 0
    jne fail64
    ; Copy 64 fixed bytes across two 4 KiB boundaries, with non-contiguous backing.
    mov edi, 0x400ff0
    mov ecx, 64
    mov al, 0x31
.fill:
    stosb
    add al, 3
    loop .fill
    mov byte [0xdfef], 0xa5
    mov byte [0x11030], 0x5a
    mov esi, 0x400ff0
    mov edi, 0x402ff0
    mov ecx, 64
    rep movsb
    mov esi, 0x400ff0
    mov edi, 0x402ff0
    mov ecx, 64
    repe cmpsb
    jne fail64
    ; Check both physical destination spans against the expected byte sequence.
    mov esi, 0xdff0
    mov ecx, 16
    mov al, 0x31
.check_first:
    cmp byte [rsi], al
    jne fail64
    inc rsi
    add al, 3
    loop .check_first
    mov esi, 0x11000
    mov ecx, 48
.check_second:
    cmp byte [rsi], al
    jne fail64
    inc rsi
    add al, 3
    loop .check_second
    cmp byte [0xdfef], 0xa5
    jne fail64
    cmp byte [0x11030], 0x5a
    jne fail64
    ; Fixed guest function: indirect call, nested direct call, stack and ABI checks.
    mov qword [0x7fc0], 0x13579bdf
    mov qword [0x8000], 0x2468ace0
    mov rbx, 0x1122334455667788
    mov r12, rsp
    mov edi, 0x402ff0
    mov esi, 64
    lea rax, [rel sum_fixture]
    call rax
    cmp rax, 9184
    jne fail64
    cmp rsp, r12
    jne fail64
    cmp rsp, 0x8000
    jne fail64
    mov rax, 0x1122334455667788
    cmp rbx, rax
    jne fail64
    cmp qword [0x7fc0], 0x13579bdf
    jne fail64
    cmp qword [0x8000], 0x2468ace0
    jne fail64
    ; Fixed second-stage handoff: copy only the embedded fixture into guest RAM.
    mov esi, ROM_BASE + stage_fixture
    mov edi, 0x12000
    mov ecx, stage_fixture_end - stage_fixture
    rep movsb
    mov esi, ROM_BASE + stage_fixture
    mov edi, 0x12000
    mov ecx, stage_fixture_end - stage_fixture
    repe cmpsb
    jne fail64
    ; Versioned, fixed-size guest handoff record (magic, version, two inputs, result).
    mov dword [0x13000], 0x50464731
    mov dword [0x13004], 1
    mov qword [0x13008], 37
    mov qword [0x13010], 5
    mov qword [0x13018], 0
    mov r13, rsp
    mov edi, 0x13000
    mov esi, 32
    mov eax, 0x12000
    call rax
    cmp eax, 0x104
    jne fail64
    cmp rsp, r13
    jne fail64
    cmp qword [0x13018], 190
    jne fail64
    cmp dword [0x13000], 0x50464731
    jne fail64
    cmp dword [0x13004], 1
    jne fail64
    cmp qword [0x13008], 37
    jne fail64
    cmp qword [0x13010], 5
    jne fail64
    mov esi, ROM_BASE + stage_fixture
    mov edi, 0x12000
    mov ecx, stage_fixture_end - stage_fixture
    repe cmpsb
    jne fail64
    ; Validate a fixed embedded image header and reject two malformed copies.
    mov esi, ROM_BASE + image_header
    mov edi, 0x14000
    mov ecx, image_end - image_header
    rep movsb
    mov edi, 0x14000
    mov esi, image_end - image_header
    call validate_image
    cmp eax, 1
    jne fail64
    mov dword [0x1400c], 4097
    call validate_image
    test eax, eax
    jnz fail64
    mov dword [0x1400c], image_end - image_payload
    mov dword [0x14010], image_end - image_payload
    call validate_image
    test eax, eax
    jnz fail64
    mov dword [0x14010], image_entry - image_payload
    call validate_image
    cmp eax, 1
    jne fail64
    ; Require byte-for-byte identity to the build-time image before copying.
    mov esi, ROM_BASE + image_header
    mov edi, 0x14000
    mov ecx, image_end - image_header
    repe cmpsb
    jne fail64
    mov esi, 0x14018
    mov edi, 0x15000
    mov ecx, [0x1400c]
    rep movsb
    mov esi, ROM_BASE + image_payload
    mov edi, 0x15000
    mov ecx, image_end - image_payload
    repe cmpsb
    jne fail64
    mov qword [0x13008], 11
    mov qword [0x13010], 9
    mov qword [0x13018], 0
    mov r13, rsp
    mov edi, 0x13000
    mov esi, 32
    mov eax, [0x14010]
    add eax, 0x15000
    call rax
    cmp eax, 0x104
    jne fail64
    cmp rsp, r13
    jne fail64
    cmp qword [0x13018], 104
    jne fail64
    mov esi, ROM_BASE + image_payload
    mov edi, 0x15000
    mov ecx, image_end - image_payload
    repe cmpsb
    jne fail64
    ; Fixed ELF64 fixture: one PT_LOAD segment, no interpreter or external input.
    mov esi, ROM_BASE + elf_image
    mov edi, 0x16000
    mov ecx, elf_end - elf_image
    rep movsb
    mov edi, 0x16000
    mov esi, elf_end - elf_image
    call validate_elf
    cmp eax, 1
    jne fail64
    mov qword [0x16018], 0x18000
    call validate_elf
    test eax, eax
    jnz fail64
    mov qword [0x16018], 0x17000
    mov qword [0x16068], 4097
    call validate_elf
    test eax, eax
    jnz fail64
    mov qword [0x16068], elf_end - elf_code + 16
    call validate_elf
    cmp eax, 1
    jne fail64
    mov esi, ROM_BASE + elf_image
    mov edi, 0x16000
    mov ecx, elf_end - elf_image
    repe cmpsb
    jne fail64
    ; Copy the validated segment and explicitly zero its memory-only tail.
    mov edi, 0x17000
    mov ecx, 4096
    mov al, 0xa5
    rep stosb
    mov esi, 0x16078
    mov edi, 0x17000
    mov ecx, [0x16060]
    rep movsb
    mov ecx, [0x16068]
    sub ecx, [0x16060]
    xor eax, eax
    rep stosb
    mov esi, ROM_BASE + elf_code
    mov edi, 0x17000
    mov ecx, elf_end - elf_code
    repe cmpsb
    jne fail64
    mov ecx, 16
    xor eax, eax
    repe scasb
    jne fail64
    cmp byte [rdi], 0xa5
    jne fail64
    mov r13, rsp
    mov edi, 17
    mov esi, 19
    mov rax, [0x16018]
    call rax
    cmp eax, 323
    jne fail64
    cmp rsp, r13
    jne fail64
    mov esi, ROM_BASE + elf_code
    mov edi, 0x17000
    mov ecx, elf_end - elf_code
    repe cmpsb
    jne fail64
    ; Fixed PE32+ fixture, one .text section and no imports or relocations.
    mov esi, ROM_BASE + pe_image
    mov edi, 0x18000
    mov ecx, pe_end - pe_image
    rep movsb
    mov edi, 0x18000
    mov esi, pe_end - pe_image
    call validate_pe
    cmp eax, 1
    jne fail64
    mov dword [0x1803c], 0x1000
    call validate_pe
    test eax, eax
    jnz fail64
    mov dword [0x1803c], 0x80
    mov dword [0x180a8], 0x2000
    call validate_pe
    test eax, eax
    jnz fail64
    mov dword [0x180a8], 0x1000
    mov dword [0x1819c], 0x400
    call validate_pe
    test eax, eax
    jnz fail64
    mov dword [0x1819c], 0x200
    call validate_pe
    cmp eax, 1
    jne fail64
    ; Execute only the original immutable fixture after exact identity comparison.
    mov esi, ROM_BASE + pe_image
    mov edi, 0x18000
    mov ecx, pe_end - pe_image
    repe cmpsb
    jne fail64
    mov edi, 0x20000
    mov ecx, 0x2000
    mov al, 0xa5
    rep stosb
    mov edi, 0x20000
    mov ecx, 0x2000
    xor eax, eax
    rep stosb
    mov esi, 0x18000
    mov edi, 0x20000
    mov ecx, [0x180d4]
    rep movsb
    mov esi, 0x18000
    add esi, [0x1819c]
    mov edi, 0x20000
    add edi, [0x18194]
    mov ecx, [0x18198]
    rep movsb
    mov esi, ROM_BASE + pe_text
    mov edi, 0x21000
    mov ecx, 0x200
    repe cmpsb
    jne fail64
    mov ecx, 32
    xor eax, eax
    repe scasb
    jne fail64
    ; Microsoft x64 integer arguments and 32-byte shadow space.
    mov r13, rsp
    mov ecx, 23
    mov edx, 7
    mov eax, [0x200a8]
    add eax, 0x20000
    sub rsp, 32
    call rax
    add rsp, 32
    cmp eax, 161
    jne fail64
    cmp rsp, r13
    jne fail64
    mov esi, ROM_BASE + pe_text
    mov edi, 0x21000
    mov ecx, 0x200
    repe cmpsb
    jne fail64
    ; Separate immutable PE32+ relocation fixture, loaded at an alternate base.
    mov edi, 0x40000
    mov ecx, 0x3000
    xor eax, eax
    rep stosb
    mov esi, ROM_BASE + reloc_image
    mov edi, 0x40000
    mov ecx, 0x200
    rep movsb
    mov esi, ROM_BASE + reloc_text
    mov edi, 0x41000
    mov ecx, 0x200
    rep movsb
    mov esi, ROM_BASE + reloc_table
    mov edi, 0x42000
    mov ecx, 0x200
    rep movsb
    cmp qword [0x41002], 0x31020
    jne fail64
    cmp dword [0x40080], 0x4550
    jne fail64
    cmp dword [0x40084], 0x00028664
    jne fail64
    cmp qword [0x400b0], 0x30000
    jne fail64
    cmp dword [0x400d0], 0x3000
    jne fail64
    cmp dword [0x40130], 0x2000
    jne fail64
    cmp dword [0x40134], 12
    jne fail64
    ; Negative tests: invalid relocation type and out-of-bounds offset.
    mov edi, 0x42000
    mov word [rdi + 8], 0x3002
    call validate_reloc
    test eax, eax
    jnz fail64
    mov word [rdi + 8], 0xafff
    call validate_reloc
    test eax, eax
    jnz fail64
    mov word [rdi + 8], 0xa002
    call validate_reloc
    cmp eax, 1
    jne fail64
    ; Apply only the validated DIR64 entry to the fixed mapped image.
    mov eax, [rdi]
    movzx ecx, word [rdi + 8]
    and ecx, 0xfff
    add eax, ecx
    add eax, 0x40000
    cmp eax, 0x41002
    jne fail64
    mov edx, 0x40000
    sub rdx, [0x400b0]
    add qword [rax], rdx
    cmp qword [0x41002], 0x41020
    jne fail64
    cmp dword [0x41020], 0x10912345
    jne fail64
    mov r13, rsp
    mov eax, [0x400a8]
    add eax, 0x40000
    sub rsp, 32
    call rax
    add rsp, 32
    cmp eax, 0x10912345
    jne fail64
    cmp rsp, r13
    jne fail64
    cmp qword [0x41002], 0x41020
    jne fail64
    cmp qword [ROM_BASE + reloc_text + 2], 0x31020
    jne fail64
    ; Fixed PE32+ import fixture: only the embedded diagnostic provider is allowed.
    mov edi, 0x50000
    mov ecx, 0x3000
    xor eax, eax
    rep stosb
    mov esi, ROM_BASE + iat_image
    mov edi, 0x50000
    mov ecx, 0x200
    rep movsb
    mov esi, ROM_BASE + iat_text
    mov edi, 0x51000
    mov ecx, 0x200
    rep movsb
    mov esi, ROM_BASE + iat_data
    mov edi, 0x52000
    mov ecx, 0x200
    rep movsb
    cmp dword [0x50080], 0x4550
    jne fail64
    cmp dword [0x50084], 0x00028664
    jne fail64
    cmp qword [0x500b0], 0x50000
    jne fail64
    cmp dword [0x50110], 0x2000
    jne fail64
    cmp dword [0x50114], 40
    jne fail64
    cmp dword [0x50168], 0x2050
    jne fail64
    cmp dword [0x5016c], 16
    jne fail64
    mov edi, 0x52000
    ; Negative cases: out-of-range thunk, wrong library, wrong symbol.
    mov qword [rdi + 0x40], 0x3000
    call validate_iat
    test eax, eax
    jnz fail64
    mov qword [rdi + 0x40], 0x2070
    mov byte [rdi + 0x60], 'x'
    call validate_iat
    test eax, eax
    jnz fail64
    mov byte [rdi + 0x60], 'p'
    mov byte [rdi + 0x72], 'X'
    call validate_iat
    test eax, eax
    jnz fail64
    mov byte [rdi + 0x72], 'P'
    call validate_iat
    cmp eax, 1
    jne fail64
    mov esi, ROM_BASE + iat_data
    mov edi, 0x52000
    mov ecx, 0x200
    repe cmpsb
    jne fail64
    ; Resolve only the known symbol to a fixed in-ROM arithmetic provider.
    lea rax, [rel iat_provider]
    mov [0x52050], rax
    cmp qword [0x52058], 0
    jne fail64
    mov r13, rsp
    mov ecx, 17
    mov edx, 25
    mov eax, [0x500a8]
    add eax, 0x50000
    sub rsp, 32
    call rax
    add rsp, 32
    cmp eax, 42
    jne fail64
    cmp rsp, r13
    jne fail64
    lea rax, [rel iat_provider]
    cmp [0x52050], rax
    jne fail64
    cmp qword [0x52040], 0x2070
    jne fail64
    cmp qword [0x52058], 0
    jne fail64
    cmp qword [ROM_BASE + iat_data + 0x50], 0x2070
    jne fail64
    mov esi, ROM_BASE + iat_text
    mov edi, 0x51000
    mov ecx, 0x200
    repe cmpsb
    jne fail64
    ; Fixed PE32+ DLL export fixture, mapped only from immutable ROM bytes.
    mov edi, 0x60000
    mov ecx, 0x4000
    xor eax, eax
    rep stosb
    mov esi, ROM_BASE + export_image
    mov edi, 0x60000
    mov ecx, 0x200
    rep movsb
    mov esi, ROM_BASE + export_text
    mov edi, 0x61000
    mov ecx, 0x200
    rep movsb
    mov esi, ROM_BASE + export_data
    mov edi, 0x62000
    mov ecx, 0x200
    rep movsb
    mov esi, ROM_BASE + export_state
    mov edi, 0x63000
    mov ecx, 0x200
    rep movsb
    cmp dword [0x600a8], 0x1040
    jne fail64
    cmp dword [0x600d0], 0x4000
    jne fail64
    cmp dword [0x63000], 0
    jne fail64
    cmp dword [0x63004], 0x11223344
    jne fail64
    cmp dword [0x60080], 0x4550
    jne fail64
    cmp dword [0x60084], 0x00038664
    jne fail64
    cmp word [0x60096], 0x2023
    jne fail64
    cmp qword [0x600b0], 0x60000
    jne fail64
    cmp dword [0x60108], 0x2000
    jne fail64
    cmp dword [0x6010c], 0x80
    jne fail64
    ; Reject an invalid ordinal, out-of-range function RVA and incorrect name.
    mov edi, 0x62000
    mov word [rdi + 0x50], 1
    call validate_export
    test eax, eax
    jnz fail64
    mov word [rdi + 0x50], 0
    mov dword [rdi + 0x40], 0x3000
    call validate_export
    test eax, eax
    jnz fail64
    mov dword [rdi + 0x40], 0x1000
    mov byte [rdi + 0x70], 'X'
    call validate_export
    test eax, eax
    jnz fail64
    mov byte [rdi + 0x70], 'P'
    call validate_export
    cmp eax, 1
    jne fail64
    mov esi, ROM_BASE + export_data
    mov edi, 0x62000
    mov ecx, 0x200
    repe cmpsb
    jne fail64
    ; Resolve the verified name and ordinal to the export address table entry.
    mov eax, [0x62020]
    add eax, 0x60000
    cmp dword [rax], 0x2070
    jne fail64
    mov eax, [0x62024]
    add eax, 0x60000
    movzx ecx, word [rax]
    cmp ecx, [0x62014]
    jae fail64
    mov eax, [0x6201c]
    add eax, 0x60000
    mov eax, [rax + rcx*4]
    add eax, 0x60000
    cmp eax, 0x61000
    jne fail64
    ; Link the fixed importer, but require lifecycle initialization before use.
    mov [0x52050], rax
    mov r13, rsp
    mov ecx, 19
    mov edx, 23
    mov eax, [0x500a8]
    add eax, 0x50000
    sub rsp, 32
    call rax
    add rsp, 32
    cmp eax, -1
    jne fail64
    cmp rsp, r13
    jne fail64
    ; Reject an unsupported lifecycle reason without changing state.
    mov edx, 99
    call call_fixed_dllmain
    test eax, eax
    jnz fail64
    cmp dword [0x63000], 0
    jne fail64
    ; DLL_PROCESS_ATTACH succeeds once.
    mov edx, 1
    call call_fixed_dllmain
    cmp eax, 1
    jne fail64
    cmp dword [0x63000], 1
    jne fail64
    mov edx, 1
    call call_fixed_dllmain
    test eax, eax
    jnz fail64
    cmp dword [0x63000], 1
    jne fail64
    mov r13, rsp
    mov ecx, 19
    mov edx, 23
    mov eax, [0x500a8]
    add eax, 0x50000
    sub rsp, 32
    call rax
    add rsp, 32
    cmp eax, 42
    jne fail64
    cmp rsp, r13
    jne fail64
    cmp qword [0x52050], 0x61000
    jne fail64
    cmp qword [0x52058], 0
    jne fail64
    mov esi, ROM_BASE + export_text
    mov edi, 0x61000
    mov ecx, 0x200
    repe cmpsb
    jne fail64
    mov esi, ROM_BASE + export_data
    mov edi, 0x62000
    mov ecx, 0x200
    repe cmpsb
    jne fail64
    ; DLL_PROCESS_DETACH clears only the fixture's state.
    mov edx, 0
    call call_fixed_dllmain
    cmp eax, 1
    jne fail64
    cmp dword [0x63000], 0
    jne fail64
    mov edx, 0
    call call_fixed_dllmain
    test eax, eax
    jnz fail64
    mov r13, rsp
    mov ecx, 19
    mov edx, 23
    mov eax, [0x500a8]
    add eax, 0x50000
    sub rsp, 32
    call rax
    add rsp, 32
    cmp eax, -1
    jne fail64
    cmp rsp, r13
    jne fail64
    mov esi, ROM_BASE + export_state
    mov edi, 0x63000
    mov ecx, 0x200
    repe cmpsb
    jne fail64
    ; Fixed PE TLS directory, two simulated thread-local blocks, no OS threads.
    cmp dword [0x60150], 0x3020
    jne fail64
    cmp dword [0x60154], 40
    jne fail64
    mov edi, 0x63020
    mov qword [0x63080], 0x64000
    call validate_tls
    test eax, eax
    jnz fail64
    mov qword [0x63080], 0x61100
    call validate_tls
    cmp eax, 1
    jne fail64
    ; Copy the fixed TLS template and zero its tail in each simulated context.
    mov rsi, [0x63020]
    mov rdx, [0x63028]
    sub rdx, rsi
    cmp edx, 8
    jne fail64
    mov edi, 0x64000
    mov ecx, edx
    rep movsb
    mov ecx, [0x63040]
    xor eax, eax
    rep stosb
    mov rsi, [0x63020]
    mov edi, 0x65000
    mov ecx, edx
    rep movsb
    mov ecx, [0x63040]
    xor eax, eax
    rep stosb
    mov rax, [0x63030]
    mov dword [rax], 0
    cmp qword [0x64000], 0x12345678
    jne fail64
    cmp qword [0x65000], 0x12345678
    jne fail64
    cmp qword [0x64008], 0
    jne fail64
    cmp qword [0x65008], 0
    jne fail64
    mov dword [0x64000], 0xabcdef01
    cmp dword [0x65000], 0x12345678
    jne fail64
    ; Invoke the two validated callbacks in table order before DllMain.
    mov dword [0x6300c], 1
    mov r13, rsp
    mov rbx, [0x63038]
    mov rax, [rbx]
    mov ecx, 0x60000
    mov edx, 1
    xor r8d, r8d
    sub rsp, 32
    call rax
    add rsp, 32
    cmp dword [0x63008], 1
    jne fail64
    mov rax, [rbx + 8]
    mov ecx, 0x60000
    mov edx, 1
    xor r8d, r8d
    sub rsp, 32
    call rax
    add rsp, 32
    cmp qword [rbx + 16], 0
    jne fail64
    cmp dword [0x63008], 2
    jne fail64
    cmp dword [0x63000], 0
    jne fail64
    mov edx, 1
    call call_fixed_dllmain
    cmp eax, 1
    jne fail64
    cmp dword [0x63008], 3
    jne fail64
    cmp dword [0x63000], 1
    jne fail64
    mov edx, 0
    call call_fixed_dllmain
    cmp eax, 1
    jne fail64
    cmp rsp, r13
    jne fail64
    cmp dword [0x63000], 0
    jne fail64
    cmp dword [0x63004], 0x11223344
    jne fail64
    cmp dword [0x64000], 0xabcdef01
    jne fail64
    cmp dword [0x65000], 0x12345678
    jne fail64
    mov esi, ROM_BASE + export_text
    mov edi, 0x61000
    mov ecx, 0x200
    repe cmpsb
    jne fail64
    ; Fixed guest exception diagnostic: #UD and #BP, no Windows SEH.
    sidt [0x71000]
    mov edi, 0x70000
    mov ecx, 4096
    xor eax, eax
    rep stosb
    lea rax, [rel fixed_ud_handler]
    mov edi, 0x70060
    call install_fixed_gate
    lea rax, [rel fixed_bp_handler]
    mov edi, 0x70030
    call install_fixed_gate
    mov word [0x71010], 4095
    mov qword [0x71012], 0x70000
    mov dword [0x71020], 0
    mov dword [0x71024], 0
    mov qword [0x7fb0], 0x13579bdf
    lidt [0x71010]
    mov r13, rsp
    mov rax, 0x1122334455667788
    mov rbx, 0x2233445566778899
    stc
fixed_ud_site:
    ud2
fixed_ud_resume:
    jnc fail64
    mov rcx, 0x1122334455667788
    cmp rax, rcx
    jne fail64
    mov rcx, 0x2233445566778899
    cmp rbx, rcx
    jne fail64
    cmp rsp, r13
    jne fail64
    cmp dword [0x71020], 1
    jne fail64
    clc
    int3
fixed_bp_resume:
    jc fail64
    mov rcx, 0x1122334455667788
    cmp rax, rcx
    jne fail64
    mov rcx, 0x2233445566778899
    cmp rbx, rcx
    jne fail64
    cmp rsp, r13
    jne fail64
    cmp dword [0x71020], 1
    jne fail64
    cmp dword [0x71024], 1
    jne fail64
    cmp qword [0x7fb0], 0x13579bdf
    jne fail64
    lidt [0x71000]
    sidt [0x71030]
    mov ax, [0x71000]
    cmp ax, [0x71030]
    jne fail64
    mov rax, [0x71002]
    cmp rax, [0x71032]
    jne fail64
    jmp fixed_exception_done
fixed_exception_done:
    ; Fixed two-module registry: provider direct refs, consumer refs, dependency ref.
    ; Reuse the previously verified mapped images; no external DLL or OS loader.
    mov qword [0x72000], 0
    mov dword [0x72008], 0
    mov dword [0x7200c], 0x11512345
    mov dword [0x6300c], 0
    mov dword [0x63008], 0
    mov qword [0x52050], 0
    cmp dword [0x63000], 0
    jne fail64
    mov r13, rsp
    mov edi, 99
    call fixed_module_acquire
    test eax, eax
    jnz fail64
    ; Acquiring the consumer implicitly acquires its single provider dependency.
    mov edi, 2
    call fixed_module_acquire
    cmp eax, 1
    jne fail64
    cmp dword [0x72000], 0
    jne fail64
    cmp dword [0x72004], 1
    jne fail64
    cmp dword [0x72008], 1
    jne fail64
    cmp dword [0x63000], 1
    jne fail64
    ; A dependency reference cannot be released as a direct reference.
    mov edi, 1
    call fixed_module_release
    test eax, eax
    jnz fail64
    mov edi, 1
    call fixed_module_acquire
    cmp eax, 1
    jne fail64
    mov edi, 2
    call fixed_module_acquire
    cmp eax, 1
    jne fail64
    cmp dword [0x72000], 1
    jne fail64
    cmp dword [0x72004], 2
    jne fail64
    cmp dword [0x72008], 1
    jne fail64
    mov edi, 2
    call fixed_module_release
    cmp eax, 1
    jne fail64
    mov edi, 1
    call fixed_module_release
    cmp eax, 1
    jne fail64
    cmp dword [0x72000], 0
    jne fail64
    cmp dword [0x72004], 1
    jne fail64
    cmp dword [0x72008], 1
    jne fail64
    cmp dword [0x63000], 1
    jne fail64
    cmp qword [0x52050], 0x61000
    jne fail64
    mov ecx, 15
    mov edx, 27
    mov eax, [0x500a8]
    add eax, 0x50000
    sub rsp, 32
    call rax
    add rsp, 32
    cmp eax, 42
    jne fail64
    ; Last consumer release clears IAT and detaches the unreferenced provider.
    mov edi, 2
    call fixed_module_release
    cmp eax, 1
    jne fail64
    cmp qword [0x72000], 0
    jne fail64
    cmp dword [0x72008], 0
    jne fail64
    cmp dword [0x63000], 0
    jne fail64
    cmp qword [0x52050], 0
    jne fail64
    mov edi, 2
    call fixed_module_release
    test eax, eax
    jnz fail64
    ; Direct-only acquisition and release must also work.
    mov edi, 1
    call fixed_module_acquire
    cmp eax, 1
    jne fail64
    cmp dword [0x63000], 1
    jne fail64
    mov edi, 1
    call fixed_module_release
    cmp eax, 1
    jne fail64
    cmp dword [0x63000], 0
    jne fail64
    cmp qword [0x72000], 0
    jne fail64
    cmp dword [0x72008], 0
    jne fail64
    cmp dword [0x7200c], 0x11512345
    jne fail64
    cmp rsp, r13
    jne fail64
    mov esi, ROM_BASE + msg64
    mov dx, 0xe9
.print:
    lodsb
    test al, al
    jz done
    out dx, al
    jmp .print
done:
    mov dx, 0xf4
    mov al, 42
    out dx, al
    jmp $
fail64:
    mov dx, 0xf4
    mov al, 3
    out dx, al
    jmp $

; Private fixed guest function. System V integer argument and return convention.
sum_fixture:
    push rbp
    mov rbp, rsp
    push rbx
    sub rsp, 8
    mov ebx, esi
    call sum_bytes
    add rsp, 8
    pop rbx
    pop rbp
    ret
sum_bytes:
    xor eax, eax
    test ebx, ebx
    jz .done
.next:
    movzx edx, byte [rdi]
    add rax, rdx
    inc rdi
    dec ebx
    jnz .next
.done:
    ret

; Position-independent, immutable build-time second-stage fixture.
; No external image or user-supplied executable is accepted.
image_header:
    dd 0x50464931, 1, 24
    dd image_end - image_payload
    dd image_entry - image_payload
    dd 0
image_payload:
    dq 0
image_entry:
stage_fixture:
    cmp esi, 32
    jne .invalid
    cmp dword [rdi], 0x50464731
    jne .invalid
    cmp dword [rdi + 4], 1
    jne .invalid
    mov rax, [rdi + 8]
    imul rax, [rdi + 16]
    add rax, 5
    mov [rdi + 24], rax
    mov eax, 0x104
    ret
.invalid:
    xor eax, eax
    ret
stage_fixture_end:
image_end:

; Validate the private fixed format; no external image or arbitrary code accepted.
; Inputs: RDI points to fixed scratch RAM, ESI is the known embedded length.
validate_image:
    xor eax, eax
    cmp esi, 24
    jb .invalid
    cmp dword [rdi], 0x50464931
    jne .invalid
    cmp dword [rdi + 4], 1
    jne .invalid
    cmp dword [rdi + 8], 24
    jne .invalid
    cmp dword [rdi + 20], 0
    jne .invalid
    mov edx, [rdi + 12]
    test edx, edx
    jz .invalid
    cmp edx, 4096
    ja .invalid
    mov ecx, esi
    sub ecx, 24
    cmp edx, ecx
    jne .invalid
    cmp dword [rdi + 16], edx
    jae .invalid
    mov eax, 1
.invalid:
    ret

; ELF64 little-endian ET_EXEC, x86-64, single fixed executable PT_LOAD.
; This is a callable bare-metal test, not a Linux userspace process.
elf_image:
    db 0x7f, 'ELF', 2, 1, 1, 0
    times 8 db 0
    dw 2, 62
    dd 1
    dq 0x17000, 64, 0
    dd 0
    dw 64, 56, 1, 0, 0, 0
    dd 1, 5
    dq 120, 0x17000, 0x17000
    dq elf_end - elf_code, elf_end - elf_code + 16, 1
elf_code:
    mov eax, edi
    imul eax, esi
    ret
elf_end:
; Only the exact fixed ELF layout and bounded segment are accepted.
validate_elf:
    xor eax, eax
    cmp esi, 120
    jb .invalid
    cmp dword [rdi], 0x464c457f
    jne .invalid
    cmp dword [rdi + 4], 0x00010102
    jne .invalid
    cmp dword [rdi + 16], 0x003e0002
    jne .invalid
    cmp dword [rdi + 20], 1
    jne .invalid
    cmp qword [rdi + 24], 0x17000
    jne .invalid
    cmp qword [rdi + 32], 64
    jne .invalid
    cmp dword [rdi + 52], 0x00380040
    jne .invalid
    cmp word [rdi + 56], 1
    jne .invalid
    cmp dword [rdi + 64], 1
    jne .invalid
    cmp dword [rdi + 68], 5
    jne .invalid
    cmp qword [rdi + 72], 120
    jne .invalid
    cmp qword [rdi + 80], 0x17000
    jne .invalid
    cmp qword [rdi + 88], 0x17000
    jne .invalid
    mov rdx, [rdi + 96]
    test rdx, rdx
    jz .invalid
    mov ecx, esi
    sub ecx, 120
    cmp rdx, rcx
    jne .invalid
    mov rcx, [rdi + 104]
    cmp rcx, rdx
    jb .invalid
    cmp rcx, 4096
    ja .invalid
    cmp qword [rdi + 112], 1
    jne .invalid
    mov eax, 1
.invalid:
    ret

; PE32+ AMD64 fixed bare-metal callable fixture, not a Windows process.
pe_image:
    dw 0x5a4d
    times 0x3c-($-pe_image) db 0
    dd 0x80
    times 0x80-($-pe_image) db 0
    dd 0x00004550
    dw 0x8664, 1
    dd 0, 0, 0
    dw 0xf0, 0x0023
    dw 0x20b
    db 0, 0
    dd 0x200, 0, 0
    dd 0x1000, 0x1000
    dq 0x20000
    dd 0x1000, 0x200
    dw 6, 0, 0, 0, 6, 0
    dd 0, 0x2000, 0x200, 0
    dw 3, 0
    dq 0x100000, 0x1000, 0x100000, 0x1000
    dd 0, 16
    times 16 dq 0
    db '.text',0,0,0
    dd 0x220, 0x1000, 0x200, 0x200
    dd 0, 0
    dw 0, 0
    dd 0x60000020
    times 0x200-($-pe_image) db 0
pe_text:
    mov eax, ecx
    imul eax, edx
    ret
    times 0x200-($-pe_text) db 0
pe_end:

; Accept only the bounded, fixed PE layout. Full original byte equality is
; separately required before loading, so no external image can execute.
validate_pe:
    xor eax, eax
    cmp esi, 0x400
    jne .invalid
    cmp word [rdi], 0x5a4d
    jne .invalid
    cmp dword [rdi + 0x3c], 0x80
    jne .invalid
    cmp dword [rdi + 0x80], 0x4550
    jne .invalid
    cmp dword [rdi + 0x84], 0x00018664
    jne .invalid
    cmp word [rdi + 0x94], 0xf0
    jne .invalid
    cmp word [rdi + 0x98], 0x20b
    jne .invalid
    cmp dword [rdi + 0xa8], 0x1000
    jne .invalid
    cmp qword [rdi + 0xb0], 0x20000
    jne .invalid
    cmp dword [rdi + 0xb8], 0x1000
    jne .invalid
    cmp dword [rdi + 0xbc], 0x200
    jne .invalid
    cmp dword [rdi + 0xd0], 0x2000
    jne .invalid
    cmp dword [rdi + 0xd4], 0x200
    jne .invalid
    cmp dword [rdi + 0x104], 16
    jne .invalid
    cmp dword [rdi + 0x190], 0x220
    jne .invalid
    cmp dword [rdi + 0x194], 0x1000
    jne .invalid
    cmp dword [rdi + 0x198], 0x200
    jne .invalid
    cmp dword [rdi + 0x19c], 0x200
    jne .invalid
    cmp dword [rdi + 0x1ac], 0x60000020
    jne .invalid
    mov eax, 1
.invalid:
    ret

; Separate PE32+ image with .text and .reloc, one DIR64 and one ABSOLUTE pad.
reloc_image:
    dw 0x5a4d
    times 0x3c-($-reloc_image) db 0
    dd 0x80
    times 0x80-($-reloc_image) db 0
    dd 0x4550
    dw 0x8664, 2
    dd 0, 0, 0
    dw 0xf0, 0x0022
    dw 0x20b
    db 0, 0
    dd 0x200, 0x200, 0
    dd 0x1000, 0x1000
    dq 0x30000
    dd 0x1000, 0x200
    dw 6, 0, 0, 0, 6, 0
    dd 0, 0x3000, 0x200, 0
    dw 3, 0x40
    dq 0x100000, 0x1000, 0x100000, 0x1000
    dd 0, 16
    times 5 dq 0
    dd 0x2000, 12
    times 10 dq 0
    db '.text',0,0,0
    dd 0x24, 0x1000, 0x200, 0x200
    dd 0, 0
    dw 0, 0
    dd 0x60000020
    db '.reloc',0,0
    dd 12, 0x2000, 0x200, 0x400
    dd 0, 0
    dw 0, 0
    dd 0x42000040
    times 0x200-($-reloc_image) db 0
reloc_text:
    ; Explicit MOV RAX, imm64 encoding, relocation target starts at byte 2.
    db 0x48, 0xb8
    dq 0x31020
    mov eax, [rax]
    ret
    times 0x20-($-reloc_text) db 0
    dd 0x10912345
    times 0x200-($-reloc_text) db 0
reloc_table:
    dd 0x1000, 12
    dw 0xa002, 0
    times 0x200-($-reloc_table) db 0
; Only the exact known block and target are allowed; no external input.
validate_reloc:
    xor eax, eax
    cmp dword [rdi], 0x1000
    jne .invalid
    cmp dword [rdi + 4], 12
    jne .invalid
    cmp word [rdi + 8], 0xa002
    jne .invalid
    cmp word [rdi + 10], 0
    jne .invalid
    mov eax, 1
.invalid:
    ret

; Fixed import fixture, two sections (.text and .idata), no real DLL loading.
iat_image:
    dw 0x5a4d
    times 0x3c-($-iat_image) db 0
    dd 0x80
    times 0x80-($-iat_image) db 0
    dd 0x4550
    dw 0x8664, 2
    dd 0, 0, 0
    dw 0xf0, 0x0023
    dw 0x20b
    db 0, 0
    dd 0x200, 0x200, 0
    dd 0x1000, 0x1000
    dq 0x50000
    dd 0x1000, 0x200
    dw 6, 0, 0, 0, 6, 0
    dd 0, 0x3000, 0x200, 0
    dw 3, 0
    dq 0x100000, 0x1000, 0x100000, 0x1000
    dd 0, 16
    dq 0
    dd 0x2000, 40
    times 10 dq 0
    dd 0x2050, 16
    times 3 dq 0
    db '.text',0,0,0
    dd 0x200, 0x1000, 0x200, 0x200
    dd 0, 0
    dw 0, 0
    dd 0x60000020
    db '.idata',0,0
    dd 0x200, 0x2000, 0x200, 0x400
    dd 0, 0
    dw 0, 0
    dd 0xc0000040
    times 0x200-($-iat_image) db 0
iat_text:
    sub rsp, 40
    db 0xff, 0x15
    dd 0x2050 - (0x1000 + ($-iat_text) + 4)
    add rsp, 40
    ret
    times 0x200-($-iat_text) db 0
iat_data:
    dd 0x2040, 0, 0, 0x2060, 0x2050
    times 5 dd 0
    times 0x40-($-iat_data) db 0
    dq 0x2070, 0
    dq 0x2070, 0
    db 'pfdiag.dll',0
    times 0x70-($-iat_data) db 0
    dw 0
    db 'PfAdd',0
    times 0x200-($-iat_data) db 0
; Exact fixed import descriptors and names, with bounded tables.
validate_iat:
    xor eax, eax
    cmp dword [rdi], 0x2040
    jne .invalid
    cmp qword [rdi + 4], 0
    jne .invalid
    cmp dword [rdi + 12], 0x2060
    jne .invalid
    cmp dword [rdi + 16], 0x2050
    jne .invalid
    cmp qword [rdi + 20], 0
    jne .invalid
    cmp qword [rdi + 28], 0
    jne .invalid
    cmp dword [rdi + 36], 0
    jne .invalid
    cmp qword [rdi + 0x40], 0x2070
    jne .invalid
    cmp qword [rdi + 0x48], 0
    jne .invalid
    cmp qword [rdi + 0x50], 0x2070
    jne .invalid
    cmp qword [rdi + 0x58], 0
    jne .invalid
    cmp dword [rdi + 0x60], 'pfdi'
    jne .invalid
    cmp dword [rdi + 0x64], 'ag.d'
    jne .invalid
    cmp word [rdi + 0x68], 'll'
    jne .invalid
    cmp byte [rdi + 0x6a], 0
    jne .invalid
    cmp word [rdi + 0x70], 0
    jne .invalid
    cmp dword [rdi + 0x72], 'PfAd'
    jne .invalid
    cmp word [rdi + 0x76], 'd'
    jne .invalid
    mov eax, 1
.invalid:
    ret
iat_provider:
    lea eax, [rcx + rdx]
    ret

; Fixed PE32+ DLL fixture with one named export, no external DLL or OS loader.
export_image:
    dw 0x5a4d
    times 0x3c-($-export_image) db 0
    dd 0x80
    times 0x80-($-export_image) db 0
    dd 0x4550
    dw 0x8664, 3
    dd 0, 0, 0
    dw 0xf0, 0x2023
    dw 0x20b
    db 0, 0
    dd 0x200, 0x400, 0
    dd 0x1040, 0x1000
    dq 0x60000
    dd 0x1000, 0x200
    dw 6, 0, 0, 0, 6, 0
    dd 0, 0x4000, 0x200, 0
    dw 3, 0
    dq 0x100000, 0x1000, 0x100000, 0x1000
    dd 0, 16
    dd 0x2000, 0x80
    times 8 dq 0
    dd 0x3020, 40
    times 6 dq 0
    db '.text',0,0,0
    dd 0x200, 0x1000, 0x200, 0x200
    dd 0, 0
    dw 0, 0
    dd 0x60000020
    db '.edata',0,0
    dd 0x200, 0x2000, 0x200, 0x400
    dd 0, 0
    dw 0, 0
    dd 0x40000040
    db '.data',0,0,0
    dd 0x200, 0x3000, 0x200, 0x600
    dd 0, 0
    dw 0, 0
    dd 0xc0000040
    times 0x200-($-export_image) db 0
export_text:
    cmp dword [abs 0x63000], 1
    jne .uninitialized
    lea eax, [rcx + rdx]
    ret
.uninitialized:
    mov eax, -1
    ret
    times 0x40-($-export_text) db 0
export_dllmain:
    xor eax, eax
    cmp rcx, 0x60000
    jne .invalid
    test r8, r8
    jnz .invalid
    cmp edx, 1
    je .attach
    test edx, edx
    jnz .invalid
    cmp dword [abs 0x63000], 1
    jne .invalid
    mov dword [abs 0x63000], 0
    jmp .success
.attach:
    cmp dword [abs 0x63000], 0
    jne .invalid
    cmp dword [abs 0x6300c], 0
    je .mark_attached
    cmp dword [abs 0x63008], 2
    jne .invalid
    mov dword [abs 0x63008], 3
.mark_attached:
    mov dword [abs 0x63000], 1
.success:
    mov eax, 1
.invalid:
    ret
    times 0x100-($-export_text) db 0
export_tls_first:
    cmp rcx, 0x60000
    jne .return
    cmp edx, 1
    jne .return
    test r8, r8
    jnz .return
    cmp dword [abs 0x63000], 0
    jne .return
    cmp dword [abs 0x63008], 0
    jne .return
    mov dword [abs 0x63008], 1
.return:
    ret
    times 0x140-($-export_text) db 0
export_tls_second:
    cmp rcx, 0x60000
    jne .return
    cmp edx, 1
    jne .return
    test r8, r8
    jnz .return
    cmp dword [abs 0x63000], 0
    jne .return
    cmp dword [abs 0x63008], 1
    jne .return
    mov dword [abs 0x63008], 2
.return:
    ret
    times 0x200-($-export_text) db 0
export_data:
    dd 0, 0
    dw 0, 0
    dd 0x2060, 1, 1, 1, 0x2040, 0x2048, 0x2050
    times 0x40-($-export_data) db 0
    dd 0x1000
    times 0x48-($-export_data) db 0
    dd 0x2070
    times 0x50-($-export_data) db 0
    dw 0
    times 0x60-($-export_data) db 0
    db 'pfdiag.dll',0
    times 0x70-($-export_data) db 0
    db 'PfAdd',0
    times 0x200-($-export_data) db 0
export_state:
    dd 0, 0x11223344, 0, 0
    times 0x20-($-export_state) db 0
    dq 0x63060, 0x63068, 0x63070, 0x63080
    dd 8, 0
    times 0x60-($-export_state) db 0
    dq 0x12345678
    times 0x70-($-export_state) db 0
    dd 0xffffffff
    times 0x80-($-export_state) db 0
    dq 0x61100, 0x61140, 0
    times 0x200-($-export_state) db 0
; Fixed TLS directory and callback bounds; only known embedded callbacks.
validate_tls:
    xor eax, eax
    cmp qword [rdi], 0x63060
    jne .invalid
    cmp qword [rdi + 8], 0x63068
    jne .invalid
    cmp qword [rdi + 16], 0x63070
    jne .invalid
    cmp qword [rdi + 24], 0x63080
    jne .invalid
    cmp dword [rdi + 32], 8
    jne .invalid
    cmp dword [rdi + 36], 0
    jne .invalid
    cmp qword [0x63080], 0x61100
    jne .invalid
    cmp qword [0x63088], 0x61140
    jne .invalid
    cmp qword [0x63090], 0
    jne .invalid
    mov eax, 1
.invalid:
    ret
; Fixed DllMain call wrapper, Microsoft x64 shadow space and alignment.
call_fixed_dllmain:
    mov ecx, 0x60000
    xor r8d, r8d
    mov eax, [0x600a8]
    add eax, 0x60000
    sub rsp, 40
    call rax
    add rsp, 40
    ret

; Accept exactly the known directory, tables and named export.
validate_export:
    xor eax, eax
    cmp dword [rdi + 12], 0x2060
    jne .invalid
    cmp dword [rdi + 16], 1
    jne .invalid
    cmp dword [rdi + 20], 1
    jne .invalid
    cmp dword [rdi + 24], 1
    jne .invalid
    cmp dword [rdi + 28], 0x2040
    jne .invalid
    cmp dword [rdi + 32], 0x2048
    jne .invalid
    cmp dword [rdi + 36], 0x2050
    jne .invalid
    cmp dword [rdi + 0x40], 0x1000
    jne .invalid
    cmp dword [rdi + 0x48], 0x2070
    jne .invalid
    cmp word [rdi + 0x50], 0
    jne .invalid
    cmp dword [rdi + 0x60], 'pfdi'
    jne .invalid
    cmp dword [rdi + 0x64], 'ag.d'
    jne .invalid
    cmp word [rdi + 0x68], 'll'
    jne .invalid
    cmp byte [rdi + 0x6a], 0
    jne .invalid
    cmp dword [rdi + 0x70], 'PfAd'
    jne .invalid
    cmp word [rdi + 0x74], 'd'
    jne .invalid
    mov eax, 1
.invalid:
    ret

; Install a fixed 64-bit interrupt gate into the isolated guest IDT.
install_fixed_gate:
    mov word [rdi], ax
    mov word [rdi + 2], 0x18
    mov word [rdi + 4], 0x8e00
    shr rax, 16
    mov word [rdi + 6], ax
    shr rax, 16
    mov dword [rdi + 8], eax
    mov dword [rdi + 12], 0
    ret

; #UD has no error code and saves the faulting instruction pointer.
fixed_ud_handler:
    push rax
    lea rax, [rel fixed_ud_site]
    cmp [rsp + 8], rax
    jne fail64
    cmp word [rsp + 16], 0x18
    jne fail64
    test qword [rsp + 24], 1
    jz fail64
    inc dword [0x71020]
    lea rax, [rel fixed_ud_resume]
    mov [rsp + 8], rax
    pop rax
    iretq

; #BP saves the following instruction pointer; no RIP adjustment.
fixed_bp_handler:
    push rax
    lea rax, [rel fixed_bp_resume]
    cmp [rsp + 8], rax
    jne fail64
    cmp word [rsp + 16], 0x18
    jne fail64
    test qword [rsp + 24], 1
    jnz fail64
    inc dword [0x71024]
    pop rax
    iretq

; Fixed registry operations, two compile-time module IDs only.
; EDI=1 provider or 2 consumer; EAX=1 success, 0 rejected.
fixed_module_acquire:
    cmp edi, 1
    je .provider
    cmp edi, 2
    jne .invalid
    cmp dword [0x72004], 2
    jae .invalid
    cmp dword [0x72004], 0
    jne .consumer_ref
    ; Verify the fixed export mapping before any state transition.
    cmp dword [0x62040], 0x1000
    jne .invalid
    cmp dword [0x63000], 0
    jne .bind
    mov edx, 1
    sub rsp, 8
    call call_fixed_dllmain
    add rsp, 8
    cmp eax, 1
    jne fail64
.bind:
    mov dword [0x72008], 1
    mov qword [0x52050], 0x61000
.consumer_ref:
    inc dword [0x72004]
    jmp .success
.provider:
    cmp dword [0x72000], 2
    jae .invalid
    cmp dword [0x63000], 0
    jne .provider_ref
    mov edx, 1
    sub rsp, 8
    call call_fixed_dllmain
    add rsp, 8
    cmp eax, 1
    jne fail64
.provider_ref:
    inc dword [0x72000]
.success:
    mov eax, 1
    ret
.invalid:
    xor eax, eax
    ret

fixed_module_release:
    cmp edi, 1
    je .provider
    cmp edi, 2
    jne .invalid
    cmp dword [0x72004], 0
    je .invalid
    dec dword [0x72004]
    jnz .success
    mov qword [0x52050], 0
    mov dword [0x72008], 0
    jmp .maybe_detach
.provider:
    cmp dword [0x72000], 0
    je .invalid
    dec dword [0x72000]
.maybe_detach:
    cmp dword [0x72000], 0
    jne .success
    cmp dword [0x72008], 0
    jne .success
    mov edx, 0
    sub rsp, 8
    call call_fixed_dllmain
    add rsp, 8
    cmp eax, 1
    jne fail64
.success:
    mov eax, 1
    ret
.invalid:
    xor eax, eax
    ret

align 8, db 0
gdt:
    dq 0
    dq 0x00cf9a000000ffff
    dq 0x00cf92000000ffff
    dq 0x00af9a000000ffff
gdt_end:
gdtr:
    dw gdt_end - gdt - 1
    dd ROM_BASE + gdt
msg16 db 'PLAYFORGE_TCI_REAL16_OK',10,0
msg32 db 'PLAYFORGE_TCI_PROTECTED32_OK',10,0
msg64 db 'PLAYFORGE_TCI_LONG64_OK',10,'PLAYFORGE_TCI_MEMORY_ALIAS_OK',10,'PLAYFORGE_TCI_PAGE_COPY_OK',10,'PLAYFORGE_TCI_FUNCTION_CALL_OK',10,'PLAYFORGE_TCI_STAGE_HANDOFF_OK',10,'PLAYFORGE_TCI_IMAGE_HEADER_OK',10,'PLAYFORGE_TCI_ELF64_LOAD_OK',10,'PLAYFORGE_TCI_PE64_LOAD_OK',10,'PLAYFORGE_TCI_PE64_RELOC_OK',10,'PLAYFORGE_TCI_PE64_IAT_OK',10,'PLAYFORGE_TCI_PE64_EXPORT_OK',10,'PLAYFORGE_TCI_PE64_DLLMAIN_OK',10,'PLAYFORGE_TCI_PE64_TLS_OK',10,'PLAYFORGE_TCI_EXCEPTION_OK',10,'PLAYFORGE_TCI_PE64_MODULES_OK',10,0
bits 16
times 0xfff0-($-$$) db 0xff
    jmp 0xf000:0x0000
times 65536-($-$$) db 0xff
