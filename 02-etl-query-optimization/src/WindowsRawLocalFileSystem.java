package ecomtech;

import java.io.File;
import java.io.FileNotFoundException;
import java.io.IOException;
import org.apache.hadoop.fs.FileStatus;
import org.apache.hadoop.fs.Path;
import org.apache.hadoop.fs.RawLocalFileSystem;
import org.apache.hadoop.fs.permission.FsPermission;

/** Adaptación local: Windows no aplica permisos POSIX al crear archivos. */
public final class WindowsRawLocalFileSystem extends RawLocalFileSystem {
    @Override
    public void setPermission(Path path, FsPermission permission) throws IOException {
        // No se requiere chmod para este prototipo local en Windows.
    }

    @Override
    public FileStatus[] listStatus(Path path) throws IOException {
        File local = pathToFile(path);
        if (!local.exists()) {
            throw new FileNotFoundException("No existe: " + path);
        }
        if (local.isFile()) {
            return new FileStatus[] {getFileStatus(path)};
        }

        File[] children = local.listFiles();
        if (children == null) {
            return new FileStatus[0];
        }

        FileStatus[] status = new FileStatus[children.length];
        for (int i = 0; i < children.length; i++) {
            status[i] = getFileStatus(new Path(path, children[i].getName()));
        }
        return status;
    }
}
