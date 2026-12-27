.text
.globl _start
.type _start,@function
_start:
 and $-16,%rsp
 sub $32,%rsp
 mov %rsp,%rsi
 mov $12,%edx
.Lread_e:
 xor %eax,%eax
 xor %edi,%edi
 syscall
 cmp $-4,%rax
 je .Lread_e
 test %rax,%rax
 jle .Lio_e
 add %rax,%rsi
 sub %rax,%rdx
 jne .Lread_e
 mov 0(%rsp),%edi
 mov 4(%rsp),%esi
 mov 8(%rsp),%edx
 call mrg_c2_ENTRY
 mov %eax,16(%rsp)
 mov %edx,20(%rsp)
 lea 16(%rsp),%rsi
 mov $8,%edx
.Lwrite_e:
 mov $1,%eax
 mov $1,%edi
 syscall
 cmp $-4,%rax
 je .Lwrite_e
 test %rax,%rax
 jle .Lio_e
 add %rax,%rsi
 sub %rax,%rdx
 jne .Lwrite_e
 xor %edi,%edi
 jmp .Lexit_e
.Lio_e:
 mov $111,%edi
.Lexit_e:
 mov $60,%eax
 syscall
 ud2
.size _start,.-_start
