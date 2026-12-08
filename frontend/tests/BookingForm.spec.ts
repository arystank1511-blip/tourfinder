import { mount } from '@vue/test-utils'

import BookingForm from '../src/components/BookingForm.vue'

const props = { pricePerAdult: 300000, seatsLeft: 4, initialAdults: 2, submitting: false }

describe('BookingForm', () => {
  it('shows errors and does not submit invalid data', async () => {
    const wrapper = mount(BookingForm, { props })

    await wrapper.get('[data-test="phone"]').setValue('123')
    await wrapper.get('form').trigger('submit')

    expect(wrapper.find('[data-test="name-error"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="phone-error"]').exists()).toBe(true)
    expect(wrapper.find('[data-test="email-error"]').exists()).toBe(true)
    expect(wrapper.emitted('submit')).toBeUndefined()
  })

  it('clears an error as soon as the field is fixed', async () => {
    const wrapper = mount(BookingForm, { props })
    await wrapper.get('form').trigger('submit')
    expect(wrapper.find('[data-test="email-error"]').exists()).toBe(true)

    await wrapper.get('[data-test="email"]').setValue('a@b.kz')

    expect(wrapper.find('[data-test="email-error"]').exists()).toBe(false)
    expect(wrapper.find('[data-test="name-error"]').exists()).toBe(true)
  })

  it('submits valid data and recalculates the total', async () => {
    const wrapper = mount(BookingForm, { props })

    await wrapper.get('[data-test="adults"]').setValue('3')
    await wrapper.get('[data-test="name"]').setValue('Арыстан Кабдеш')
    await wrapper.get('[data-test="phone"]').setValue('+7 707 000 00 00')
    await wrapper.get('[data-test="email"]').setValue('a@b.kz')
    await wrapper.get('form').trigger('submit')

    expect(wrapper.get('[data-test="total"]').text().replace(/\s/g, ' ')).toBe('900 000 ₸')
    expect(wrapper.emitted('submit')?.[0]?.[0]).toEqual({
      customer_name: 'Арыстан Кабдеш',
      phone: '+7 707 000 00 00',
      email: 'a@b.kz',
      adults: 3,
    })
  })

  it('never offers more tourists than seats left', () => {
    const wrapper = mount(BookingForm, { props: { ...props, seatsLeft: 2, initialAdults: 5 } })
    const options = wrapper.findAll('[data-test="adults"] option').map((o) => o.text())
    expect(options).toEqual(['1', '2'])
  })
})
