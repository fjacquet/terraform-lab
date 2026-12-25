// Ten tasks; each prints the compute node it ran on
workflow {
    items = channel.of(1..10)
    sayHello(items)
}

process sayHello {
    debug true
    input:
    val n

    script:
    """
    echo "task $n on \$(hostname)"
    """
}
