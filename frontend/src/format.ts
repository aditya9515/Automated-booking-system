export function money(value: string) {
  const [whole, fraction = '00'] = value.split('.')
  return `₹${BigInt(whole).toLocaleString('en-IN')}.${fraction.padEnd(2, '0')}`
}
export const eventDate = (value: string) =>
  new Date(value).toLocaleString('en-IN', {
    day: 'numeric',
    month: 'short',
    year: 'numeric',
    hour: 'numeric',
    minute: '2-digit',
    timeZoneName: 'short',
  })
export const localDateTime = (value: string) => {
  const date = new Date(value)
  return new Date(date.getTime() - date.getTimezoneOffset() * 60000)
    .toISOString()
    .slice(0, 16)
}

export function purchaseTotal(price: string, tickets: number): string {
  const [whole, fraction = '00'] = price.split('.')
  const paise =
    (BigInt(whole) * 100n + BigInt(fraction.padEnd(2, '0'))) * BigInt(tickets)
  return `${paise / 100n}.${String(paise % 100n).padStart(2, '0')}`
}
