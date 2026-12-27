# Appended to the generated assembly only for the test binary.
# The private callee labels and this harness share one translation unit.
.text
.macro probe name, body
.globl \name
.type \name,@function
\name:
 sub $8,%rsp
 mov %ecx,(%rsp)
 mov %rdi,%rcx
 mov %esi,%edi
 mov %edx,%esi
 mov %rsp,%rdx
 call \body
 add $8,%rsp
 shl $32,%rdx
 or %rdx,%rax
 ret
.size \name,.-\name
.endm
probe probe_read_c2, .L0_body
probe probe_write_c2, .L1_body
probe probe_take_c2, .L2_body
probe probe_relay_c2, .L8_body
