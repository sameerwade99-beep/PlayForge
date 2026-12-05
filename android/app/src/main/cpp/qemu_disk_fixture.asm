; Fixed diagnostic disk, 1 MiB. No arbitrary input or OS.
bits 16
org 0x7c00
    cli
    xor ax, ax
    mov ds, ax
    mov es, ax
    mov ss, ax
    mov sp, 0x7c00
    sti
    cld
    mov [drive], dl
    mov si, entered
    call trace
    mov bx, 0x55aa
    mov ah, 0x41
    int 0x13
    jc failed
    cmp bx, 0xaa55
    jne failed
    test cx, 1
    jz failed
    mov si, edd_ok
    call trace
    mov si, dap
    mov dl, [drive]
    mov ah, 0x42
    int 0x13
    jc failed
    cmp word [0x8000], 0x1234
    jne failed
    cmp word [0x81fe], 0x1234
    jne failed
    mov si, read_ok
    call trace
%ifdef READ_ONLY
    mov si, readonly_success
    mov bx, 42
    jmp report
%endif
    mov di, 0x8000
    mov cx, 256
    mov ax, 0x5aa5
    rep stosw
    mov word [dap+2], 1
    mov si, dap
    mov dl, [drive]
    mov ax, 0x4300
    int 0x13
    jc failed
    mov si, write_ok
    call trace
    xor ax, ax
    mov di, 0x8000
    mov cx, 256
    rep stosw
    mov word [dap+2], 1
    mov si, dap
    mov dl, [drive]
    mov ah, 0x42
    int 0x13
    jc failed
    mov si, 0x8000
    mov cx, 256
verify:
    lodsw
    cmp ax, 0x5aa5
    jne failed
    loop verify
    mov si, success
    mov bx, 42
    jmp report
failed:
    mov si, failure
    mov bx, 1
report:
    mov dx, 0xe9
.next:
    lodsb
    test al, al
    jz .exit
    out dx, al
    jmp .next
.exit:
    mov dx, 0xf4
    mov ax, bx
    out dx, ax
    cli
    hlt
    jmp $
trace:
    pushf
    push ax
    push dx
    push si
    mov dx, 0xe9
.next:
    lodsb
    test al, al
    jz .done
    out dx, al
    jmp .next
.done:
    pop si
    pop dx
    pop ax
    popf
    ret
drive: db 0
align 4, db 0
dap: db 16, 0
    dw 1
    dw 0x8000, 0
    dq 1
entered: db "PLAYFORGE_DISK_BOOT_ENTRY", 10, 0
edd_ok: db "PLAYFORGE_DISK_EDD_OK", 10, 0
read_ok: db "PLAYFORGE_DISK_READ_OK", 10, 0
write_ok: db "PLAYFORGE_DISK_WRITE_OK", 10, 0
readonly_success: db "PLAYFORGE_DISK_READ_ONLY_OK", 10, 0
success: db "PLAYFORGE_TCI_DISK_SNAPSHOT_RW_OK", 10, 0
failure: db "PLAYFORGE_TCI_DISK_SNAPSHOT_RW_FAILED", 10, 0
times 510-($-$$) db 0
dw 0xaa55
times 256 dw 0x1234
times 1048576-($-$$) db 0
