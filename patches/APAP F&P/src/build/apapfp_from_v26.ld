SECTIONS { . = 0x08023800; .fp2 : { *(.fp2*) } . = 0x0803BF80; .text : { *(.text*) *(.rodata*) *(.data*) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }
