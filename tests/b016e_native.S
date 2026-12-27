.text
.globl mrg_loop
mrg_loop:
 sub $8,%rsp
 call body
 add $8,%rsp
 shl $32,%rdx
 mov %eax,%eax
 or %rdx,%rax
 ret
body:
 .incbin "loop.bin"
.section .note.GNU-stack,"",@progbits
