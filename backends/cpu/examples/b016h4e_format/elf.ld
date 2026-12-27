ENTRY(_start)
PHDRS {
    text PT_LOAD FILEHDR PHDRS FLAGS(5);
    stack PT_GNU_STACK FLAGS(6);
}
SECTIONS {
    . = 0x400000 + SIZEOF_HEADERS;
    .text : SUBALIGN(1) { *(.text) } :text
    /DISCARD/ : { *(.note*) *(.data*) *(.bss*) }
}
