/-
中文：若解码器对每条有效消息都能还原编码结果，则编码在有效消息上是单射。
English: If decoding after encoding recovers every valid message, encoding is
injective on valid messages. The round-trip property is an explicit hypothesis.
-/

namespace CryptoMath

theorem encode_injective_on_valid
    {Message Wire : Type}
    (valid : Message → Prop)
    (encode : Message → Wire)
    (decode : Wire → Option Message)
    (roundTrip : ∀ message, valid message → decode (encode message) = some message)
    {first second : Message}
    (firstValid : valid first)
    (secondValid : valid second)
    (sameEncoding : encode first = encode second) :
    first = second := by
  have sameDecoding : some first = some second := calc
    some first = decode (encode first) := (roundTrip first firstValid).symm
    _ = decode (encode second) := congrArg decode sameEncoding
    _ = some second := roundTrip second secondValid
  cases sameDecoding
  rfl

#print axioms encode_injective_on_valid

end CryptoMath
