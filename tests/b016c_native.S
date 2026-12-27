.text
.globl add_mrg
add_mrg:
 sub $8,%rsp
 call add_body
 add $8,%rsp
 shl $32,%rdx
 or %rdx,%rax
 ret
add_body:
 .incbin "op2.bin"
.globl mul_mrg
mul_mrg:
 sub $8,%rsp
 call mul_body
 add $8,%rsp
 shl $32,%rdx
 mov %eax,%eax
 or %rdx,%rax
 ret
mul_body:
 .incbin "op3.bin"
.section .note.GNU-stack,"",@progbits
