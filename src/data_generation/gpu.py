"""One advisory lock shared by capture, replay and robot qualification."""
import fcntl


def acquire_gpu_lock(repo):
    path=repo/'outputs/generation_gpu.lock'
    path.parent.mkdir(parents=True,exist_ok=True)
    stream=path.open('a')
    try:
        fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BaseException:
        stream.close()
        raise
    return stream
