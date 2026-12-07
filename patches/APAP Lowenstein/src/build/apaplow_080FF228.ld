SECTIONS { . = 0x0803E000; .text : { *(.text*) *(.rodata*) *(.data*) } . = 0x0803BA00; .lwtail : { *(.lwtail) *(.lwtail2) *(.lwtail3) } /DISCARD/ : { *(.ARM.*) *(.comment) *(.note*) } }
