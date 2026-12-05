; Fixed diagnostic only: 64 KiB x86 real-mode ROM, no disk or network.
bits 16
org 0
start:
    cli
    cld
    mov ax, cs
    mov ds, ax
    mov ax, 6
    mov bx, 7
    mul bx
    cmp ax, 42
    jne failed
    mov si, success
    mov dx, 0xe9
write:
    lodsb
    test al, al
    jz done
    out dx, al
    jmp write
done:
    mov dx, 0xf4
    mov al, 42
    out dx, al
    jmp halt
failed:
    mov dx, 0xf4
    mov al, 1
    out dx, al
halt:
    hlt
    jmp halt
success db 'PLAYFORGE_TCI_X86_ARITHMETIC_OK', 10, 0
times 0xfff0-($-$$) db 0xff
    jmp 0xf000:0x0000
times 65536-($-$$) db 0xff
