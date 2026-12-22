/* ************************************************************************** */
/*                                                                            */
/*                                                        :::      ::::::::   */
/*   decoder.c                                          :+:      :+:    :+:   */
/*                                                    +:+ +:+         +:+     */
/*   By: Codex <codex@openai.com>                    #+  +:+       +#+        */
/*                                                +#+#+#+#+#+   +#+           */
/*   Created: 2026/12/22 08:44:50 by Codex             #+#    #+#             */
/*   Updated: 2026/12/22 08:44:50 by Codex            ###   ########.fr       */
/*                                                                            */
/* ************************************************************************** */

#include "minitalk.h"
#include <assert.h>

static void	decode_byte(unsigned int value)
{
	int	bit;
	int	sig;

	bit = 7;
	while (bit >= 0)
	{
		sig = SIGUSR1;
		if ((value >> bit) & 1U)
			sig = SIGUSR2;
		assert(decode_signal(sig, getpid()) == SIGUSR1);
		bit--;
	}
}

int	main(void)
{
	unsigned int	value;

	assert(decode_signal(SIGUSR1, 0) == 0);
	assert(decode_signal(SIGUSR2, -1) == 0);
	value = 1;
	while (value <= 255)
	{
		decode_byte(value);
		value++;
	}
	decode_byte(0);
	assert(get_receiver_finished() == 0);
	set_receiver_bonus(1);
	decode_byte(0);
	assert(get_receiver_finished() == 1);
	assert(decode_signal(SIGUSR1, getpid()) == SIGUSR2);
	return (0);
}
