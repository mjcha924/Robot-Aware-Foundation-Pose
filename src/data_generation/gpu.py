"""One advisory lock shared by capture, replay and robot qualification."""
import fcntl
import os


def acquire_gpu_lock(repo):
    path=repo/'outputs/generation_gpu.lock'
    path.parent.mkdir(parents=True,exist_ok=True)
    inherited=os.environ.get('ROBOT_GENERATION_GPU_LOCK_FD')
    if inherited is not None:
        fd=int(inherited)
        actual=os.fstat(fd);expected=path.stat()
        if (actual.st_dev,actual.st_ino)!=(expected.st_dev,expected.st_ino):
            raise ValueError('Inherited GPU lock refers to a different file')
        stream=os.fdopen(os.dup(fd),'a')
        try:fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
        except BaseException:
            stream.close();raise
        return stream
    stream=path.open('a')
    try:
        fcntl.flock(stream,fcntl.LOCK_EX|fcntl.LOCK_NB)
    except BaseException:
        stream.close()
        raise
    return stream
