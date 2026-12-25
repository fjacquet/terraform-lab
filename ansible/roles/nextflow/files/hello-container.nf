// Three tasks, each in an Ubuntu container (rootless Podman on the compute node); prints the container hostname (Podman's container ID, not the node) and the image OS.
// The image needs bash: Nextflow runs every task through /bin/bash, and Alpine has only sh.
workflow {
    items = channel.of(1..3)
    sayHelloContainer(items)
}

process sayHelloContainer {
    debug true
    container 'docker.io/library/ubuntu:latest'

    input:
    val n

    script:
    """
    echo "task $n in container \$(hostname): \$(. /etc/os-release && echo \$PRETTY_NAME)"
    """
}
