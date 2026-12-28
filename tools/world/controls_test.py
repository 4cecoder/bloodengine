from controls import update,city,struct


def check():
    b=(city.WORLD/"traffic.bin").read_bytes()
    result=update(b)
    n,m=struct.unpack_from("<II",b,4)
    start=20+4*n
    assert result[:start]==b[:start] and result[start+7*m:]==b[start+7*m:]
    assert sum(bool(k&8) for k in result[start+6:start+7*m:7])>100
    assert update(result)==result


if __name__=="__main__":
    check()
