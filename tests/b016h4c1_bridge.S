.text
.globl invoke_c1
.type invoke_c1,@function
# uint64_t invoke_c1(entry, a, b, fuel); pack EDX:EAX.
invoke_c1:
 push %rbx
 push %rbp
 push %r12
 push %r13
 push %r14
 push %r15
 sub $8,%rsp
 mov %rdi,%r10
 mov %esi,%edi
 mov %edx,%esi
 mov %ecx,%edx
 mov $0x12345678,%ebx
 mov $0x23456789,%ebp
 mov $0x3456789a,%r12d
 mov $0x456789ab,%r13d
 mov $0x56789abc,%r14d
 mov %rsp,%r15
 test $15,%rsp
 jnz .Labi_error
 call *%r10
 cmp %rsp,%r15
 jne .Labi_error
 cmp $0x12345678,%rbx
 jne .Labi_error
 cmp $0x23456789,%rbp
 jne .Labi_error
 cmp $0x3456789a,%r12
 jne .Labi_error
 cmp $0x456789ab,%r13
 jne .Labi_error
 cmp $0x56789abc,%r14
 jne .Labi_error
 shl $32,%rdx
 or %rdx,%rax
 add $8,%rsp
 pop %r15
 pop %r14
 pop %r13
 pop %r12
 pop %rbp
 pop %rbx
 ret
.Labi_error:
 ud2
.size invoke_c1,.-invoke_c1
.section .note.GNU-stack,"",@progbits
