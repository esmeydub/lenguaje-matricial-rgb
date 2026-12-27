.text
.globl invoke
invoke:
 sub $8,%rsp
 call chain_1
 add $8,%rsp
 shl $32,%rdx
 or %rdx,%rax
 ret
.section .note.GNU-stack,"",@progbits
