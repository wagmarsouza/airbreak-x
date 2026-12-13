SECTIONS { . = 0x0803EA10; .text : { *(.text*) *(.rodata*) *(.data*) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }
