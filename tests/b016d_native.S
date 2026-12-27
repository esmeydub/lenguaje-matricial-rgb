.text
.globl mrg14
mrg14:
 sub $8,%rsp
 call body14
 add $8,%rsp
 shl $32,%rdx
 mov %eax,%eax
 or %rdx,%rax
 ret
body14:
 .incbin "op14.bin"
.globl mrg15
mrg15:
 sub $8,%rsp
 call body15
 add $8,%rsp
 shl $32,%rdx
 mov %eax,%eax
 or %rdx,%rax
 ret
body15:
 .incbin "op15.bin"
.globl mrg16
mrg16:
 sub $8,%rsp
 call body16
 add $8,%rsp
 shl $32,%rdx
 mov %eax,%eax
 or %rdx,%rax
 ret
body16:
 .incbin "op16.bin"
.globl mrg17
mrg17:
 sub $8,%rsp
 call body17
 add $8,%rsp
 shl $32,%rdx
 mov %eax,%eax
 or %rdx,%rax
 ret
body17:
 .incbin "op17.bin"
.section .note.GNU-stack,"",@progbits
